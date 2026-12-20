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
    fun `as a record button a tap starts a recording, and the next one stops it`() {
        val mode = PocketTile.Mode.RECORD
        assertEquals(PocketTile.Tap.RECORD, PocketTile.tap(mode, recording = false, holdingMicrophone = false))
        assertEquals(PocketTile.Tap.RECORD, PocketTile.tap(mode, recording = false, holdingMicrophone = true))
        assertEquals(PocketTile.Tap.STOP, PocketTile.tap(mode, recording = true, holdingMicrophone = true))
    }

    @Test
    fun `as a listening switch a tap turns the microphone on and off`() {
        val mode = PocketTile.Mode.POCKET
        assertEquals(PocketTile.Tap.TURN_ON, PocketTile.tap(mode, recording = false, holdingMicrophone = false))
        assertEquals(PocketTile.Tap.TURN_OFF, PocketTile.tap(mode, recording = false, holdingMicrophone = true))
    }

    @Test
    fun `as a listening switch a tap never ends a recording`() =
        assertEquals(PocketTile.Tap.SHOW_APP, PocketTile.tap(PocketTile.Mode.POCKET, recording = true, holdingMicrophone = true))

    @Test
    fun `an unknown mode is a record button`() =
        assertEquals(PocketTile.Mode.RECORD, PocketTile.Mode.from("something else"))

    @Test
    fun `a request is delivered once, and the latest wins`() {
        PocketTileState.ask(PocketTile.Request.STOP, 0)
        PocketTileState.ask(PocketTile.Request.RECORD, 0)
        assertEquals(PocketTile.Request.RECORD, PocketTileState.take(0))
        assertNull(PocketTileState.take(0))
    }

    @Test
    fun `an abandoned request to open the microphone lapses, one to turn off does not`() {
        val late = PocketTileState.LASTS_MS + 1
        PocketTileState.ask(PocketTile.Request.RECORD, 0)
        assertNull(PocketTileState.take(late))
        PocketTileState.ask(PocketTile.Request.ON, 0)
        assertNull(PocketTileState.take(late))
        PocketTileState.ask(PocketTile.Request.OFF, 0)
        assertEquals(PocketTile.Request.OFF, PocketTileState.take(late))
    }
}
