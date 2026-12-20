package expo.modules.rawaudio

import android.content.Context

/**
 * Which job the tile has, kept where the tile can read it while the app is not
 * running.
 */
internal object PocketTileMode {
    private const val PREFS = "pocket_tile"
    private const val KEY = "mode"

    fun read(context: Context): PocketTile.Mode =
        PocketTile.Mode.from(context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getString(KEY, null))

    fun write(context: Context, mode: PocketTile.Mode) {
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putString(KEY, mode.wire).apply()
        PocketTileState.mode = mode
        PocketTileService.refresh()
    }
}
