package net.akadventure.fairbanksweather;

/** Chooses the Play in-app update flow. High-priority updates (4 or 5) use the immediate flow. */
public final class PlayUpdatePolicy {
    public static final int HIGH_PRIORITY = 4;

    private PlayUpdatePolicy() {}

    public static boolean useImmediate(int updatePriority) {
        return updatePriority >= HIGH_PRIORITY;
    }
}
