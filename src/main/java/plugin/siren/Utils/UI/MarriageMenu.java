package plugin.siren.Utils.UI;

import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.server.core.Message;
import com.hypixel.hytale.server.core.entity.entities.Player;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import plugin.siren.Marriage;

import javax.annotation.Nonnull;

/**
 * Opens the Marriage menu. The one body shared by {@code /marriage} and the
 * {@code Marriage_Menu} Controls key, so both show the same refusal and the same page.
 */
public final class MarriageMenu {

    private MarriageMenu(){}

    /**
     * Opens the menu for a player. Must run on the player's own world thread, outside any
     * system (the command hops there with {@code runAsync(..., world)}; the key event
     * already arrives there).
     */
    public static void open(@Nonnull Store<EntityStore> store, @Nonnull Ref<EntityStore> ref,
                            @Nonnull Player player, @Nonnull PlayerRef playerRef){
        if(!Marriage.getConfig().get().ifMenuEnabled()){
            playerRef.sendMessage(Message.translation("server.marriage.menu.disabled"));
            return;
        }
        player.getPageManager().openCustomPage(ref, store, new MarriageUIPage(playerRef));
    }
}
