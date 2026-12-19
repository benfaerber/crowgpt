package expo.modules.rawaudio

/** What a tap on the Quick Settings tile means, apart from Android so it runs on the JVM. */
internal object PocketTile {
    enum class Request(val wire: String) { RECORD("record"), STOP("stop") }

    fun tap(recording: Boolean): Request = if (recording) Request.STOP else Request.RECORD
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
     * How long a request may wait. A tap on a locked phone can be abandoned at
     * the PIN, and must not start a recording the next time the app happens to
     * be launched.
     */
    const val LASTS_MS = 60_000L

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
        return if (nowMs - askedAtMs > LASTS_MS) null else request
    }
}
