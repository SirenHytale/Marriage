package plugin.siren.Utils.Bond;

import com.hypixel.hytale.builtin.mounts.MountedComponent;
import com.hypixel.hytale.builtin.mounts.vehicle.BoatComponent;
import com.hypixel.hytale.component.CommandBuffer;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.server.core.Message;
import com.hypixel.hytale.server.core.modules.entity.component.TransformComponent;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.world.ParticleUtil;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import org.joml.Vector3d;
import org.joml.Vector3dc;
import plugin.siren.Marriage;
import plugin.siren.Utils.MarriageConfig;
import plugin.siren.Utils.Registry.MarriageRecord;

import javax.annotation.Nonnull;
import javax.annotation.Nullable;
import java.awt.Color;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * The Honeymoon Voyage: a married couple riding the SAME {@value #BOAT_ITEM_ID} earn bond XP for every minute
 * aboard together, and hearts rise from the boat now and then.
 *
 * <p>Driven from {@code MarriagePresenceSystem}'s two-second tick, one call per married player, on that world's
 * thread with that tick's command buffer - nothing here reads ECS state from anywhere else. Both partners
 * tick, so the couple's state is stamped and a second call inside {@link #DEDUP_MILLIS} is ignored.</p>
 *
 * <p>The state holds only primitives (no Refs), is dropped the moment the pair is no longer aboard together,
 * on a partner's disconnect ({@link #forget}) and at shutdown ({@link #clear}).</p>
 */
public final class VoyageManager {

    /** The boat item this voyage is about; {@code BoatComponent.getSourceItem} is the item that spawned the boat. */
    public static final String BOAT_ITEM_ID = "Marriage_HoneymoonBoat";

    /** Vanilla particle system (NPC/Emotions), the same one the kiss emote's default uses. */
    private static final String HEARTS_PARTICLE = "Hearts";

    private static final long XP_INTERVAL_MILLIS = 60_000L;
    private static final long HEARTS_INTERVAL_MILLIS = 6_000L;
    private static final long DEDUP_MILLIS = 1_000L;
    /**
     * Blocks the boat must cover (horizontally) in a minute for that minute to count: a voyage is sailing, not two
     * people sitting in a boat parked on the lawn. Rowing covers this in a few seconds.
     */
    private static final double MIN_TRAVEL_PER_MINUTE = 16.0;
    /** A larger jump between two samples (about 2 s apart) is a teleport or a world change, not rowing. */
    private static final double MAX_STEP_BLOCKS = 16.0;
    /** How far above the boat's origin the hearts spawn, in blocks. */
    private static final double HEARTS_HEIGHT = 2.2;

    /** Marriage key (first partner's UUID string) -> voyage state. */
    private static final Map<String, Voyage> VOYAGES = new ConcurrentHashMap<>();

    /** Set once the mount component turns out to be unavailable (module absent): the feature then stays off. */
    private static volatile boolean unavailable;

    private static final class Voyage {
        final String playerOne;
        final String playerTwo;
        long lastStamp;
        long lastXp;
        long lastHearts;
        double lastX = Double.NaN;
        double lastZ = Double.NaN;
        double travelled;

        Voyage(String playerOne, String playerTwo, long now){
            this.playerOne = playerOne;
            this.playerTwo = playerTwo;
            this.lastStamp = now;
            this.lastXp = now;
            this.lastHearts = 0L;
        }
    }

    private VoyageManager(){}

    /**
     * One look at one married player. Must be called on the world thread that owns {@code ref}'s store, from
     * inside a system tick (the command buffer is that tick's).
     *
     * @param partnerRef the partner's entity when they are online on this same store, else null.
     */
    public static void tick(@Nonnull CommandBuffer<EntityStore> commandBuffer, @Nonnull Ref<EntityStore> ref,
                            @Nullable Ref<EntityStore> partnerRef, @Nonnull PlayerRef playerRef,
                            @Nonnull MarriageRecord record){
        if(unavailable){
            return;
        }
        String key = record.getPlayer1Uuid();

        Ref<EntityStore> boat = sharedHoneymoonBoat(commandBuffer, ref, partnerRef);
        if(boat == null){
            if(!VOYAGES.isEmpty()){
                VOYAGES.remove(key);
            }
            return;
        }

        MarriageConfig config = Marriage.getConfig().get();
        double perMinute = config.getVoyageBondXpPerMinute();
        if(perMinute <= 0.0){
            return;
        }

        long now = System.currentTimeMillis();
        Voyage voyage = VOYAGES.get(key);
        boolean started = false;
        if(voyage == null){
            voyage = new Voyage(record.getPlayer1Uuid(), record.getPlayer2Uuid(), now);
            VOYAGES.put(key, voyage);
            started = true;
        }

        boolean award = false;
        synchronized(voyage){
            if(!started && now - voyage.lastStamp < DEDUP_MILLIS){
                return;
            }
            voyage.lastStamp = now;

            if(started){
                BondManager.sendToCouple(record, Message.translation("server.marriage.voyage.started")
                        .color(Color.PINK));
            }

            if(now - voyage.lastHearts >= HEARTS_INTERVAL_MILLIS){
                voyage.lastHearts = now;
                spawnHearts(commandBuffer, boat);
            }

            TransformComponent boatTransform = commandBuffer.getComponent(boat, TransformComponent.getComponentType());
            if(boatTransform != null){
                double x = boatTransform.getPosition().x();
                double z = boatTransform.getPosition().z();
                if(!Double.isNaN(voyage.lastX)){
                    double step = Math.hypot(x - voyage.lastX, z - voyage.lastZ);
                    if(step <= MAX_STEP_BLOCKS){
                        voyage.travelled += step;
                    }
                }
                voyage.lastX = x;
                voyage.lastZ = z;
            }

            if(now - voyage.lastXp >= XP_INTERVAL_MILLIS){
                voyage.lastXp = now;
                award = voyage.travelled >= MIN_TRAVEL_PER_MINUTE;
                voyage.travelled = 0.0;
            }
        }
        // Outside the voyage lock: addXp takes the registry lock and saves.
        if(award){
            BondManager.addXp(playerRef.getUuid(), perMinute, BondXpReason.VOYAGE);
        }
    }

    /**
     * The boat both partners are seated on, when it is a Honeymoon Boat; null otherwise. Seats are compared by
     * entity index (a {@code Ref} has no {@code equals}); both riders are on this store.
     */
    @Nullable
    private static Ref<EntityStore> sharedHoneymoonBoat(@Nonnull CommandBuffer<EntityStore> commandBuffer,
                                                        @Nonnull Ref<EntityStore> ref,
                                                        @Nullable Ref<EntityStore> partnerRef){
        if(partnerRef == null || !partnerRef.isValid()){
            return null;
        }
        MountedComponent mine;
        MountedComponent theirs;
        try {
            mine = commandBuffer.getComponent(ref, MountedComponent.getComponentType());
            if(mine == null){
                return null; // the overwhelmingly common case: not riding anything
            }
            theirs = commandBuffer.getComponent(partnerRef, MountedComponent.getComponentType());
        } catch(LinkageError missing){
            // MountPlugin not loaded: its classes cannot resolve. Stay off rather than throw every tick. Only a
            // linkage failure disables the voyage; any other error propagates once and the next tick tries again.
            unavailable = true;
            Marriage.LOGGER.atWarning().log("Honeymoon Voyage disabled: the mount component is unavailable (%s).", missing.toString());
            return null;
        }
        if(theirs == null){
            return null;
        }

        Ref<EntityStore> boat = mine.getMountedToEntity();
        Ref<EntityStore> theirBoat = theirs.getMountedToEntity();
        if(boat == null || theirBoat == null || !boat.isValid() || !theirBoat.isValid()
                || boat.getIndex() != theirBoat.getIndex()){
            return null;
        }

        BoatComponent boatComponent;
        try {
            boatComponent = commandBuffer.getComponent(boat, BoatComponent.getComponentType());
        } catch(LinkageError missing){
            unavailable = true;
            Marriage.LOGGER.atWarning().log("Honeymoon Voyage disabled: the boat component is unavailable (%s).", missing.toString());
            return null;
        }
        if(boatComponent == null || !BOAT_ITEM_ID.equals(boatComponent.getSourceItem())){
            return null;
        }
        return boat;
    }

    private static void spawnHearts(@Nonnull CommandBuffer<EntityStore> commandBuffer, @Nonnull Ref<EntityStore> boat){
        TransformComponent transform = commandBuffer.getComponent(boat, TransformComponent.getComponentType());
        if(transform == null){
            return;
        }
        Vector3dc at = transform.getPosition();
        ParticleUtil.spawnParticleEffect(HEARTS_PARTICLE, new Vector3d(at.x(), at.y() + HEARTS_HEIGHT, at.z()), commandBuffer);
    }

    /** Ends any voyage this player is part of. Safe from any thread (the disconnect event). */
    public static void forget(@Nonnull UUID player){
        if(VOYAGES.isEmpty()){
            return;
        }
        String id = player.toString();
        VOYAGES.values().removeIf(voyage -> id.equalsIgnoreCase(voyage.playerOne) || id.equalsIgnoreCase(voyage.playerTwo));
    }

    /** Drops every voyage. Called from shutdown. */
    public static void clear(){
        VOYAGES.clear();
    }
}
