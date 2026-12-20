package expo.modules.rawaudio

/** What a tap on the Quick Settings tile means, apart from Android so it runs on the JVM. */
internal object PocketTile {
    enum class Request(val wire: String) { RECORD("record"), STOP("stop"), ON("on"), OFF("off") }

    enum class Mode(val wire: String) {
        RECORD("record"), POCKET("pocket");

        companion object {
            fun from(wire: String?): Mode = entries.firstOrNull { it.wire == wire } ?: RECORD
        }
    }

    enum class Tap(val request: Request?) {
        RECORD(Request.RECORD), STOP(Request.STOP), TURN_ON(Request.ON), TURN_OFF(Request.OFF), SHOW_APP(null)
    }

    /**
     * As a listening switch, a tap during a recording opens the app instead of
     * closing the microphone: ending a capture is not what that tile is for.
     */
    fun tap(mode: Mode, recording: Boolean, holdingMicrophone: Boolean): Tap = when (mode) {
        Mode.RECORD -> if (recording) Tap.STOP else Tap.RECORD
        Mode.POCKET -> when {
            recording -> Tap.SHOW_APP
            holdingMicrophone -> Tap.TURN_OFF
            else -> Tap.TURN_ON
        }
    }
}

/**
 * The channel between the tile and the module, which Android and the JS
 * runtime create separately.
 *
 * A request waits here until JS takes it, because the tap may be what starts
 * the app. It is held in memory rather than in the launch intent so that no
 * other app can open the microphone by launching ours with the right extra.
 */
internal object PocketTileState {
    /**
     * How long a request that opens the microphone may wait. A tap on a locked
     * phone can be abandoned at the PIN, and must not open it the next time the
     * app happens to be launched. Turning listening off never lapses.
     */
    const val LASTS_MS = 60_000L

    private var pending: PocketTile.Request? = null
    private var askedAtMs = 0L

    @Volatile
    var mode = PocketTile.Mode.RECORD

    @Volatile
    var isRecording: () -> Boolean = { false }

    @Volatile
    var onRequest: (() -> Unit)? = null

    val hasRequest: Boolean
        @Synchronized get() = pending != null

    @Synchronized
    fun ask(request: PocketTile.Request, nowMs: Long) {
        pending = request
        askedAtMs = nowMs
    }

    @Synchronized
    fun take(nowMs: Long): PocketTile.Request? {
        val request = pending
        pending = null
        val lapses = request != PocketTile.Request.OFF
        return if (lapses && nowMs - askedAtMs > LASTS_MS) null else request
    }
}
