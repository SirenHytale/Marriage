package plugin.siren.Events.Interactions;

import com.hypixel.hytale.codec.Codec;
import com.hypixel.hytale.codec.KeyedCodec;
import com.hypixel.hytale.codec.builder.BuilderCodec;
import com.hypixel.hytale.codec.validation.Validators;
import com.hypixel.hytale.component.CommandBuffer;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.protocol.InteractionType;
import com.hypixel.hytale.server.core.Message;
import com.hypixel.hytale.server.core.asset.type.entityeffect.config.EntityEffect;
import com.hypixel.hytale.server.core.entity.InteractionContext;
import com.hypixel.hytale.server.core.entity.effect.EffectControllerComponent;
import com.hypixel.hytale.server.core.modules.entity.component.TransformComponent;
import com.hypixel.hytale.server.core.modules.interaction.interaction.CooldownHandler;
import com.hypixel.hytale.server.core.modules.interaction.interaction.config.SimpleInstantInteraction;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.Universe;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import plugin.siren.Marriage;
import plugin.siren.Utils.Bond.BondManager;
import plugin.siren.Utils.Bond.BondXpReason;
import plugin.siren.Utils.Registry.MarriageManager;
import plugin.siren.Utils.Registry.MarriageRecord;
import plugin.siren.Utils.TreatManager;

import javax.annotation.Nonnull;
import java.awt.Color;
import java.util.UUID;

/**
 * {@code MarriageShareTreat}: the step a couple treat (Heart Chocolates, Rose Wine) runs after its own
 * {@code ApplyEffect}. When the eater is married and the spouse is online, in the same world and within
 * {@code Radius}, the spouse gets the same EntityEffect and the couple earns {@code BondXp} (at most once per
 * couple per {@code Treat-Share-Cooldown-Minutes}; the effect is still shared inside the cooldown).
 *
 * <p>Never fails the chain: every early exit, and any throw, simply finishes, so a single or lone player eats
 * exactly as they would without this step. Runs inside the interaction chain, which ticks on the eater's world
 * thread with that store's command buffer; the spouse is only touched when they live in the same store.</p>
 */
public class MarriageShareTreatInteraction extends SimpleInstantInteraction {

    public static final String ID = "MarriageShareTreat";

    public static final BuilderCodec<MarriageShareTreatInteraction> CODEC = BuilderCodec
            .builder(MarriageShareTreatInteraction.class, MarriageShareTreatInteraction::new, SimpleInstantInteraction.CODEC)
            .documentation("Shares the treat's EntityEffect with the eater's online spouse nearby and awards bond XP, then always finishes.")
            .append(new KeyedCodec<String>("EffectId", Codec.STRING),
                    (interaction, value) -> interaction.effectId = value,
                    (interaction) -> interaction.effectId)
            .addValidator(Validators.nonNull())
            .add()
            .append(new KeyedCodec<Double>("BondXp", Codec.DOUBLE),
                    (interaction, value) -> interaction.bondXp = value,
                    (interaction) -> interaction.bondXp)
            .add()
            .append(new KeyedCodec<Double>("Radius", Codec.DOUBLE),
                    (interaction, value) -> interaction.radius = value,
                    (interaction) -> interaction.radius)
            .add()
            .build();

    private String effectId;
    private double bondXp = 2.0;
    private double radius = 8.0;

    /** Whether the effect id has been looked up (and, if it failed, warned about) yet. */
    private volatile boolean validated;

    @Override
    protected void firstRun(@Nonnull InteractionType type, @Nonnull InteractionContext context,
                            @Nonnull CooldownHandler cooldownHandler){
        try {
            share(context);
        } catch(Throwable throwable){
            Marriage.LOGGER.atWarning().withCause(throwable).log("MarriageShareTreat threw; the treat was still eaten.");
        }
    }

    private void share(@Nonnull InteractionContext context){
        EntityEffect effect = resolveEffect();
        if(effect == null){
            return;
        }

        Ref<EntityStore> ref = context.getEntity();
        CommandBuffer<EntityStore> commandBuffer = context.getCommandBuffer();
        if(ref == null || !ref.isValid() || commandBuffer == null){
            return;
        }

        PlayerRef self = commandBuffer.getComponent(ref, PlayerRef.getComponentType());
        if(self == null || !self.isValid()){
            return;
        }
        UUID selfUuid = self.getUuid();
        MarriageRecord record = MarriageManager.getRecord(selfUuid);
        if(record == null){
            return;
        }
        UUID partnerUuid = record.getPartnerUuid(selfUuid);
        PlayerRef partner = partnerUuid == null ? null : Universe.get().getPlayer(partnerUuid);
        if(partner == null || !partner.isValid()){
            return;
        }

        // Same store or nothing: the spouse's components belong to whichever world thread owns them.
        Ref<EntityStore> partnerRef = partner.getReference();
        if(partnerRef == null || !partnerRef.isValid() || partnerRef.getStore() != ref.getStore()){
            return;
        }

        // A spouse on the respawn screen cannot enjoy a treat.
        if(commandBuffer.getComponent(partnerRef, com.hypixel.hytale.server.core.modules.entity.damage.DeathComponent.getComponentType()) != null){
            return;
        }

        TransformComponent selfTransform = commandBuffer.getComponent(ref, TransformComponent.getComponentType());
        TransformComponent partnerTransform = commandBuffer.getComponent(partnerRef, TransformComponent.getComponentType());
        double range = Math.max(0.0, this.radius);
        if(selfTransform == null || partnerTransform == null
                || selfTransform.getPosition().distanceSquared(partnerTransform.getPosition()) > range * range){
            return;
        }

        EffectControllerComponent controller = commandBuffer.getComponent(partnerRef, EffectControllerComponent.getComponentType());
        if(controller == null){
            return;
        }
        // The eater's own chain runs vanilla's tier guard (skip when a stronger tier is active); the spouse gets
        // the same courtesy, so a shared T1 never replaces a T2 or T3 they already have.
        if(hasStrongerTier(controller, this.effectId)){
            return;
        }
        // Null owner, like a self-applied vanilla effect: a buff from a loved one is not a hit to attribute.
        controller.addEffect(partnerRef, effect, commandBuffer, null);

        self.sendMessage(Message.translation("server.marriage.treat.sharedByYou")
                .param("partnerUsername", partner.getUsername())
                .color(Color.PINK));
        partner.sendMessage(Message.translation("server.marriage.treat.sharedWithYou")
                .param("username", self.getUsername())
                .color(Color.PINK));

        if(this.bondXp > 0.0 && TreatManager.tryClaimXp(record)){
            BondManager.addXp(selfUuid, this.bondXp, BondXpReason.TREAT);
        }
    }

    /**
     * True when {@code effectId} ends in a tier ({@code _T1}) and the target already has the same effect at a
     * higher tier ({@code _T2} .. {@code _T9}), as vanilla's {@code HealthRegen_Buff_T*} and
     * {@code FruitVeggie_Buff_T*} families are named.
     */
    private static boolean hasStrongerTier(@Nonnull EffectControllerComponent controller, @Nonnull String effectId){
        int cut = effectId.lastIndexOf("_T");
        if(cut < 0 || cut + 2 >= effectId.length()){
            return false;
        }
        int tier;
        try {
            tier = Integer.parseInt(effectId.substring(cut + 2));
        } catch(NumberFormatException notTiered){
            return false;
        }
        String base = effectId.substring(0, cut + 2);
        for(int higher = tier + 1; higher <= 9; higher++){
            EntityEffect stronger = EntityEffect.getAssetMap().getAsset(base + higher);
            if(stronger != null && controller.hasEffect(stronger)){
                return true;
            }
        }
        return false;
    }

    /** Looks the effect up, and warns once, clearly, when the id does not resolve. */
    private EntityEffect resolveEffect(){
        if(this.effectId == null){
            return null;
        }
        EntityEffect effect = EntityEffect.getAssetMap().getAsset(this.effectId);
        if(!this.validated){
            this.validated = true;
            if(effect == null){
                Marriage.LOGGER.atWarning().log(
                        "MarriageShareTreat: EffectId '%s' is not a known EntityEffect; the treat will not be shared. Check the item's interaction JSON.",
                        this.effectId);
            }
        }
        return effect;
    }
}
