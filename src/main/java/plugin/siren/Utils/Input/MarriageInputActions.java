package plugin.siren.Utils.Input;

import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.server.core.Message;
import com.hypixel.hytale.server.core.entity.entities.Player;
import com.hypixel.hytale.server.core.event.events.player.PlayerInputActionEvent;
import com.hypixel.hytale.server.core.modules.entity.damage.DeathComponent;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import plugin.siren.Marriage;
import plugin.siren.Utils.EmoteManager;
import plugin.siren.Utils.HomeManager;
import plugin.siren.Utils.MarriageUtil;
import plugin.siren.Utils.UI.MarriageMenu;

import javax.annotation.Nonnull;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * The five partner hotkeys: Hytale input actions ({@code Server/InputActions/Marriage_*.json}, shipped
 * unbound) the player binds under Settings > Controls.
 *
 * <p>Every key calls the very same shared method its command calls - {@link MarriageMenu#open} for
 * {@code /marriage}, {@link MarriageUtil#teleportToPartner} for {@code /marry tp},
 * {@link HomeManager#travelHome} for {@code /marry home}, {@link EmoteManager#perform} for
 * {@code /marry kiss} and {@code /marry hug} - so the feature toggles, bond-perk gates, cooldowns and
 * messages cannot drift. The one thing a command gets from the engine that a key does not is the permission
 * node, so it is re-checked here under the same rule the commands use ({@code Cmd-Permission}).</p>
 *
 * <p>Events arrive on the world thread (engine: {@code PlayerInputActionEvent}), so the Store is used directly,
 * outside any system. Only Started is handled; Completed and Canceled mean nothing to a one-shot action.</p>
 */
public final class MarriageInputActions {

    public static final String MENU = "Marriage_Menu";
    public static final String PARTNER_TELEPORT = "Marriage_PartnerTeleport";
    public static final String TRAVEL_HOME = "Marriage_TravelHome";
    public static final String KISS = "Marriage_Kiss";
    public static final String HUG = "Marriage_Hug";

    private static final String[] ACTION_IDS = {MENU, PARTNER_TELEPORT, TRAVEL_HOME, KISS, HUG};

    /** Least time between two accepted presses of one action for one player (the engine allows 60 a second). */
    private static final long MIN_ACTION_INTERVAL_MILLIS = 400L;

    /** Player UUID -> per action, the last accepted press in epoch millis. */
    private static final Map<UUID, long[]> LAST_ACTION_MILLIS = new ConcurrentHashMap<>();

    private MarriageInputActions(){}

    /**
     * Registers the Started listeners. Called once from {@code Marriage.setup()}. The engine ignores an
     * action id nobody defined, so this is safe even when the asset files are absent. The plugin's own
     * registry removes the listeners at shutdown.
     */
    public static void register(@Nonnull Marriage plugin){
        int registered = 0;
        for(int index = 0; index < ACTION_IDS.length; index++){
            final int action = index;
            if(plugin.registerInputAction(PlayerInputActionEvent.Started.class, ACTION_IDS[index],
                    event -> onStarted(event, action)) != null){
                registered++;
            }
        }
        Marriage.LOGGER.atInfo().log("Marriage Controls keys registered (%d of %d).", registered, ACTION_IDS.length);
    }

    /** Drops a disconnected player's rate-limit state. Safe from any thread. */
    public static void forget(@Nonnull UUID uuid){
        LAST_ACTION_MILLIS.remove(uuid);
    }

    /** Drops everything. Called from shutdown. */
    public static void clear(){
        LAST_ACTION_MILLIS.clear();
    }

    private static void onStarted(@Nonnull PlayerInputActionEvent.Started event, int action){
        try {
            handleStarted(event, action);
        } catch(Throwable throwable){
            Marriage.LOGGER.atWarning().withCause(throwable).log(
                    "Marriage Controls key '%s' threw on Started.", event.getActionId());
        }
    }

    private static void handleStarted(@Nonnull PlayerInputActionEvent.Started event, int action){
        Ref<EntityStore> ref = event.getPlayerRef();
        PlayerRef playerRef = event.getPlayerRefComponent();
        UUID uuid = playerRef.getUuid();
        if(uuid == null || !ref.isValid() || !playerRef.isValid()){
            return;
        }

        // A held or mashed key (up to 60 Started a second) cannot flood the gates. Silent: the dropped
        // presses are the same press.
        long now = System.currentTimeMillis();
        long[] last = LAST_ACTION_MILLIS.computeIfAbsent(uuid, key -> new long[ACTION_IDS.length]);
        synchronized(last){
            if(now - last[action] < MIN_ACTION_INTERVAL_MILLIS){
                return;
            }
            last[action] = now;
        }

        // Switched off by the server: the keys still show in Controls (the client lists every action the pack
        // ships), so say why the press did nothing instead of staying silent.
        if(!Marriage.getConfig().get().ifInputActionsEnabled()){
            playerRef.sendMessage(Message.translation("server.marriage.input.disabled").color(java.awt.Color.GRAY));
            return;
        }

        Store<EntityStore> store = ref.getStore();

        // The respawn page is open while dead.
        if(store.getComponent(ref, DeathComponent.getComponentType()) != null){
            return;
        }

        // An open inventory, chest, bench or another page owns the keyboard. A page of ours does not count
        // for the Menu key, which simply reopens the menu as /marriage would.
        Player player = event.getPlayer();
        Object page = player.getPageManager().getCustomPage();
        if(!player.getWindowManager().getWindows().isEmpty()){
            return;
        }
        if(page != null && (action != 0 || page.getClass().getClassLoader() != MarriageInputActions.class.getClassLoader())){
            return;
        }

        plugin.siren.Commands.MarryCmd marry = plugin.siren.Commands.MarryCmd.get();
        switch(action){
            case 0 -> {
                if(denied(playerRef, plugin.siren.Commands.MarriageCmd.get(), "marriage")){
                    return;
                }
                MarriageMenu.open(store, ref, player, playerRef);
            }
            case 1 -> {
                if(denied(playerRef, marry == null ? null : marry.getTpCmd(), "marriage.tp")){
                    return;
                }
                MarriageUtil.teleportToPartner(playerRef);
            }
            case 2 -> {
                if(denied(playerRef, marry == null ? null : marry.getHomeCmd(), "marriage.home")){
                    return;
                }
                HomeManager.travelHome(store, ref, playerRef);
            }
            case 3 -> {
                if(denied(playerRef, marry == null ? null : marry.getEmoteCmd(EmoteManager.Emote.KISS), null)){
                    return;
                }
                EmoteManager.perform(store, ref, playerRef, EmoteManager.Emote.KISS);
            }
            case 4 -> {
                if(denied(playerRef, marry == null ? null : marry.getEmoteCmd(EmoteManager.Emote.HUG), null)){
                    return;
                }
                EmoteManager.perform(store, ref, playerRef, EmoteManager.Emote.HUG);
            }
            default -> { }
        }
    }

    /**
     * The command's own permission rule, asked of the registered command itself ({@code AbstractCommand.hasPermission}):
     * its explicit node when {@code Cmd-Permission} is on, and otherwise the node the engine generates for it, so a
     * server's deny on {@code /marry tp} also stops the Teleport key. Falls back to the plain node check only if the
     * command was never registered. Says so in the engine's own wording.
     */
    private static boolean denied(@Nonnull PlayerRef playerRef,
                                  @javax.annotation.Nullable com.hypixel.hytale.server.core.command.system.AbstractCommand command,
                                  @javax.annotation.Nullable String fallbackNode){
        boolean allowed;
        if(command != null){
            allowed = command.hasPermission(playerRef);
        } else if(fallbackNode != null){
            boolean required = "marriage".equals(fallbackNode) || Marriage.getConfig().get().ifCmdPermission();
            allowed = !required || playerRef.hasPermission(fallbackNode);
        } else {
            allowed = true;
        }
        if(allowed){
            return false;
        }
        playerRef.sendMessage(Message.translation("server.commands.parsing.error.noPermissionForCommand"));
        return true;
    }
}
