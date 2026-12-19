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
    fun `a tap starts a recording, and the next one stops it`() {
        assertEquals(PocketTile.Request.RECORD, PocketTile.tap(recording = false))
        assertEquals(PocketTile.Request.STOP, PocketTile.tap(recording = true))
    }

    @Test
    fun `a request is delivered once, and the latest wins`() {
        PocketTileState.ask(PocketTile.Request.STOP, 0)
        PocketTileState.ask(PocketTile.Request.RECORD, 0)
        assertEquals(PocketTile.Request.RECORD, PocketTileState.take(0))
        assertNull(PocketTileState.take(0))
    }

    @Test
    fun `an abandoned request lapses`() {
        PocketTileState.ask(PocketTile.Request.RECORD, 0)
        assertNull(PocketTileState.take(PocketTileState.LASTS_MS + 1))
    }
}
