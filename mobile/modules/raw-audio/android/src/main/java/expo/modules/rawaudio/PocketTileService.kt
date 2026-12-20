package expo.modules.rawaudio

import android.annotation.SuppressLint
import android.app.PendingIntent
import android.app.StatusBarManager
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.graphics.drawable.Icon
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import android.service.quicksettings.Tile
import android.service.quicksettings.TileService
import androidx.annotation.RequiresApi

/**
 * The record button, or the pocket listening switch, as a Quick Settings tile.
 *
 * Opening the microphone goes through the app: Android refuses a microphone
 * service started from the background, and a tile is not among its
 * exemptions. Stopping a recording or listening needs no screen, so it does
 * not open one.
 *
 * It is deliberately not an "active" tile: those keep their last drawn state, and
 * one whose process had been killed would go on claiming to record or listen.
 */
class PocketTileService : TileService() {

    override fun onStartListening() {
        visible = this
        PocketTileState.mode = PocketTileMode.read(this)
        draw()
    }

    override fun onStopListening() {
        if (visible === this) visible = null
    }

    override fun onClick() {
        val tap = PocketTile.tap(
            PocketTileMode.read(this),
            PocketTileState.isRecording(),
            ListeningService.running,
        )
        tap.request?.let { PocketTileState.ask(it, SystemClock.elapsedRealtime()) }
        when (tap) {
            PocketTile.Tap.RECORD, PocketTile.Tap.TURN_ON, PocketTile.Tap.SHOW_APP -> openApp()
            PocketTile.Tap.STOP -> PocketTileState.onRequest?.invoke()
            PocketTile.Tap.TURN_OFF -> turnOff()
        }
    }

    /** With the app gone the request waits for its next launch, and the microphone is let go now. */
    private fun turnOff() {
        val deliver = PocketTileState.onRequest
        if (deliver != null) {
            deliver()
            return
        }
        ListeningService.onStopRequested?.invoke()
        ListeningService.stop(this)
    }

    /**
     * On a locked phone Android asks for the PIN itself before launching.
     * Wrapping this in unlockAndRun makes it ask twice, and the second request
     * is dropped while the lock screen is still closing, so nothing opens.
     */
    @SuppressLint("StartActivityAndCollapseDeprecated")
    private fun openApp() {
        val launch = packageManager.getLaunchIntentForPackage(packageName) ?: return
        launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
            startActivityAndCollapse(
                PendingIntent.getActivity(
                    this, 0, launch,
                    PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT,
                ),
            )
        } else {
            @Suppress("DEPRECATION")
            startActivityAndCollapse(launch)
        }
    }

    private fun draw() {
        val tile = qsTile ?: return
        val recording = PocketTileState.isRecording()
        val listening = ListeningService.running
        val pocket = PocketTileState.mode == PocketTile.Mode.POCKET
        tile.label = getString(label(PocketTileState.mode))
        tile.state = if (recording || (pocket && listening)) Tile.STATE_ACTIVE else Tile.STATE_INACTIVE
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            tile.subtitle = when {
                recording -> "Recording"
                !pocket -> "Tap to record"
                listening -> "Listening"
                else -> "Off"
            }
        }
        tile.updateTile()
    }

    companion object {
        @SuppressLint("StaticFieldLeak")
        @Volatile
        private var visible: PocketTileService? = null

        private fun label(mode: PocketTile.Mode): Int = when (mode) {
            PocketTile.Mode.RECORD -> R.string.pocket_tile_label
            PocketTile.Mode.POCKET -> R.string.pocket_tile_listen_label
        }

        /** Redraw the tile if the panel happens to be open. */
        fun refresh() {
            val tile = visible ?: return
            Handler(Looper.getMainLooper()).post { tile.draw() }
        }

        /** Ask Android to offer the tile to the user, who has to accept it. */
        @RequiresApi(Build.VERSION_CODES.TIRAMISU)
        fun offer(context: Context, onAnswer: (String) -> Unit) {
            context.getSystemService(StatusBarManager::class.java).requestAddTileService(
                ComponentName(context, PocketTileService::class.java),
                context.getString(label(PocketTileMode.read(context))),
                Icon.createWithResource(context, R.drawable.ic_pocket_tile),
                context.mainExecutor,
            ) { result ->
                onAnswer(
                    when (result) {
                        StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_ADDED -> "added"
                        StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_ALREADY_ADDED -> "alreadyAdded"
                        StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_NOT_ADDED -> "declined"
                        else -> "failed"
                    },
                )
            }
        }
    }
}
