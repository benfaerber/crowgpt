package expo.modules.rawaudio

import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class PocketTileTest {
    @After
    fun clear() {
        PocketTileState.take(0)
    }

    @Test
    fun `a tap turns on a closed microphone`() =
        assertEquals(PocketTile.Tap.TURN_ON, PocketTile.tap(holdingMicrophone = false, recording = false))

    @Test
    fun `a tap turns off a held microphone`() =
        assertEquals(PocketTile.Tap.TURN_OFF, PocketTile.tap(holdingMicrophone = true, recording = false))

    @Test
    fun `a tap never ends a recording`() {
        assertEquals(PocketTile.Tap.SHOW_APP, PocketTile.tap(holdingMicrophone = true, recording = true))
        assertEquals(PocketTile.Tap.SHOW_APP, PocketTile.tap(holdingMicrophone = false, recording = true))
    }

    @Test
    fun `a request is delivered once, and the latest wins`() {
        PocketTileState.ask(PocketTile.Request.OFF, 0)
        PocketTileState.ask(PocketTile.Request.ON, 0)
        assertEquals(PocketTile.Request.ON, PocketTileState.take(0))
        assertNull(PocketTileState.take(0))
    }

    @Test
    fun `an abandoned request to turn on lapses, one to turn off does not`() {
        val late = PocketTileState.ON_LASTS_MS + 1
        PocketTileState.ask(PocketTile.Request.ON, 0)
        assertNull(PocketTileState.take(late))
        PocketTileState.ask(PocketTile.Request.OFF, 0)
        assertEquals(PocketTile.Request.OFF, PocketTileState.take(late))
    }
}
