package expo.modules.rawaudio

/** What a tap on the Quick Settings tile means, apart from Android so it runs on the JVM. */
internal object PocketTile {
    enum class Request(val wire: String) { ON("on"), OFF("off") }

    enum class Tap { TURN_ON, TURN_OFF, SHOW_APP }

    /**
     * A tap during a recording opens the app instead of closing the microphone:
     * ending a capture is the one mistake here that cannot be undone.
     */
    fun tap(holdingMicrophone: Boolean, recording: Boolean): Tap = when {
        recording -> Tap.SHOW_APP
        holdingMicrophone -> Tap.TURN_OFF
        else -> Tap.TURN_ON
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
     * How long a request to turn on may wait. A tap on a locked phone can be
     * abandoned at the PIN, and must not open the microphone the next time the
     * app happens to be launched.
     */
    const val ON_LASTS_MS = 60_000L

    private var pending: PocketTile.Request? = null
    private var askedAtMs = 0L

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
        val lapsed = request == PocketTile.Request.ON && nowMs - askedAtMs > ON_LASTS_MS
        return if (lapsed) null else request
    }
}
