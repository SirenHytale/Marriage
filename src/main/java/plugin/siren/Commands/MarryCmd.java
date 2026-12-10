package plugin.siren.Commands;

import com.hypixel.hytale.server.core.command.system.basecommands.AbstractCommandCollection;
import plugin.siren.Commands.Marry.*;

public class MarryCmd extends AbstractCommandCollection {
    /** The registered instance and the subcommands the Controls keys mirror (they answer the engine's permission rule). */
    private static volatile MarryCmd instance;
    private final TPCmd tpCmd = new TPCmd();
    private final HomeCmd homeCmd = new HomeCmd();
    private final java.util.Map<plugin.siren.Utils.EmoteManager.Emote, EmoteCmd> emoteCmds =
            new java.util.EnumMap<>(plugin.siren.Utils.EmoteManager.Emote.class);

    public MarryCmd(){
        super("marry","server.commands.marry.desc");

        this.addSubCommand(new MarryPlayerCmd());
        this.addSubCommand(new PartnerCmd());
        this.addSubCommand(this.tpCmd);
        this.addSubCommand(new MessageCmd());
        this.addSubCommand(new GiftCmd());
        this.addSubCommand(new DivorceCmd());
        this.addSubCommand(new MarriedListCmd());

        // 2.1.0 - the bond and the perks it unlocks.
        this.addSubCommand(new BondCmd());
        this.addSubCommand(this.homeCmd);
        this.addSubCommand(new SetHomeCmd());
        this.addSubCommand(new ClearHomeCmd());
        this.addSubCommand(new ChestCmd());
        this.addSubCommand(new ChannelCmd());
        this.addSubCommand(new LetterCmd());
        this.addSubCommand(new RenewCmd());

        // One verb per emote rather than an "emote <kind>" argument - see EmoteCmd.
        for(plugin.siren.Utils.EmoteManager.Emote emote : plugin.siren.Utils.EmoteManager.Emote.values()){
            EmoteCmd emoteCmd = new EmoteCmd(emote);
            this.emoteCmds.put(emote, emoteCmd);
            this.addSubCommand(emoteCmd);
        }

        this.setPermissionGroups("hytale:None");
        instance = this;
    }

    @javax.annotation.Nullable
    public static MarryCmd get(){
        return instance;
    }

    @javax.annotation.Nonnull
    public TPCmd getTpCmd(){
        return this.tpCmd;
    }

    @javax.annotation.Nonnull
    public HomeCmd getHomeCmd(){
        return this.homeCmd;
    }

    @javax.annotation.Nullable
    public EmoteCmd getEmoteCmd(@javax.annotation.Nonnull plugin.siren.Utils.EmoteManager.Emote emote){
        return this.emoteCmds.get(emote);
    }
}
