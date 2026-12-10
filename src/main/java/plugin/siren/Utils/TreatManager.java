package plugin.siren.Utils;

import plugin.siren.Marriage;
import plugin.siren.Utils.Registry.MarriageRecord;

import javax.annotation.Nonnull;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Bond-XP cooldown for shared treats: one award per couple per
 * {@code Treat-Share-Cooldown-Minutes}. Transient on purpose - a restart forgetting it costs at most one extra
 * couple of XP. Keyed by the first partner's UUID string, which names the marriage. Bounded by the number of
 * marriages and pruned of expired entries.
 */
public final class TreatManager {

    /** Marriage key -> epoch millis the next award is allowed. */
    private static final Map<String, Long> NEXT_AWARD = new ConcurrentHashMap<>();

    private static final int PRUNE_THRESHOLD = 128;

    private TreatManager(){}

    /** Claims the couple's XP slot. True when the caller should grant the XP now. */
    public static boolean tryClaimXp(@Nonnull MarriageRecord record){
        long now = System.currentTimeMillis();
        long window = (long) (Marriage.getConfig().get().getTreatShareCooldownMinutes() * 60_000.0);
        String key = record.getPlayer1Uuid();
        boolean[] granted = {false};
        NEXT_AWARD.compute(key, (k, until) -> {
            if(until != null && until > now){
                return until;
            }
            granted[0] = true;
            return now + window;
        });
        if(NEXT_AWARD.size() > PRUNE_THRESHOLD){
            NEXT_AWARD.values().removeIf(until -> until <= now);
        }
        return granted[0];
    }

    // No per-player forget on disconnect, deliberately: dropping the entry would let a couple reset the
    // cooldown by relogging. Expired entries are pruned above and everything is dropped at shutdown.

    public static void clear(){
        NEXT_AWARD.clear();
    }
}
