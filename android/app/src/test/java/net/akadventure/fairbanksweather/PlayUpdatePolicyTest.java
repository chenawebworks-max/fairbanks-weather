package net.akadventure.fairbanksweather;

import org.junit.Test;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

public class PlayUpdatePolicyTest {
    @Test public void highPriorityUsesImmediate() {
        assertTrue(PlayUpdatePolicy.useImmediate(4));
        assertTrue(PlayUpdatePolicy.useImmediate(5));
    }

    @Test public void normalPriorityUsesFlexible() {
        assertFalse(PlayUpdatePolicy.useImmediate(0));
        assertFalse(PlayUpdatePolicy.useImmediate(3));
    }
}
