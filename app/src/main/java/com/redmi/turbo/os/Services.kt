package com.redmi.turbo.os
import androidx.core.graphics.drawable.toBitmap

import android.accessibilityservice.AccessibilityService
import android.accessibilityservice.GestureDescription
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.app.usage.UsageEvents
import android.app.usage.UsageStatsManager
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.graphics.PixelFormat
import android.os.Build
import android.os.IBinder
import android.provider.Settings
import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification
import android.util.Log
import android.view.Gravity
import android.view.View
import android.view.WindowManager
import android.view.accessibility.AccessibilityEvent
import androidx.compose.runtime.snapshotFlow
import androidx.compose.ui.platform.ComposeView
import androidx.core.app.NotificationCompat
import androidx.core.app.ServiceCompat
import androidx.core.content.ContextCompat
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleOwner
import androidx.lifecycle.LifecycleRegistry
import androidx.lifecycle.ViewModelStore
import androidx.lifecycle.ViewModelStoreOwner
import androidx.lifecycle.setViewTreeLifecycleOwner
import androidx.lifecycle.setViewTreeViewModelStoreOwner
import androidx.savedstate.SavedStateRegistry
import androidx.savedstate.SavedStateRegistryController
import androidx.savedstate.SavedStateRegistryOwner
import androidx.savedstate.setViewTreeSavedStateRegistryOwner
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.distinctUntilChanged
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlin.math.roundToInt

class RedmiAdminReceiver : android.app.admin.DeviceAdminReceiver()

class RedmiAccessibilityService : AccessibilityService() {

    companion object {
        @Volatile
        var instance: RedmiAccessibilityService? = null

        fun lockScreen(ctx: Context? = null): Boolean {
            if (instance?.performGlobalAction(GLOBAL_ACTION_LOCK_SCREEN) == true) return true
            if (ctx != null) {
                try {
                    val dpm = ctx.getSystemService(android.app.admin.DevicePolicyManager::class.java)
                    val cn = android.content.ComponentName(ctx, RedmiAdminReceiver::class.java)
                    if (dpm.isAdminActive(cn)) {
                        dpm.lockNow()
                        return true
                    }
                } catch (_: Exception) {}
            }
            return false
        }

        fun screenshot(): Boolean =
            instance?.performGlobalAction(GLOBAL_ACTION_TAKE_SCREENSHOT) ?: false

        fun tap(x: Float, y: Float): Boolean {
            val s = instance ?: return false
            val p = android.graphics.Path()
            p.moveTo(x, y)
            val g = GestureDescription.Builder()
                .addStroke(GestureDescription.StrokeDescription(p, 0L, 50L))
                .build()
            return s.dispatchGesture(g, null, null)
        }
    }

    override fun onServiceConnected() {
        instance = this
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        if (event?.eventType == AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED) {
            event.packageName?.toString()?.let { Fg.pkg = it }
        }
    }

    override fun onInterrupt() {}

    override fun onUnbind(intent: Intent?): Boolean {
        instance = null
        return super.onUnbind(intent)
    }
}

class RedmiNotificationListener : NotificationListenerService() {
    override fun onListenerConnected() = refresh()
    override fun onNotificationPosted(sbn: StatusBarNotification?) = refresh()
    override fun onNotificationRemoved(sbn: StatusBarNotification?) = refresh()

    private fun refresh() {
        try {
            NotifHolder.items = activeNotifications
                .filter {
                    !it.isOngoing && it.packageName != packageName &&
                        (it.notification.flags and Notification.FLAG_GROUP_SUMMARY) == 0
                }
                .sortedByDescending { it.postTime }
                .take(8)
                .map {
                    val ex = it.notification.extras
                    NotifItem(
                        it.key, it.packageName,
                        ex.getCharSequence(Notification.EXTRA_TITLE)?.toString() ?: "",
                        ex.getCharSequence(Notification.EXTRA_TEXT)?.toString() ?: "",
                        it.postTime
                    )
                }
        } catch (e: Exception) {
            Log.w("RedmiNL", "refresh failed", e)
        }
    }
}

class OverlayOwner : LifecycleOwner, SavedStateRegistryOwner, ViewModelStoreOwner {
    private val registry = LifecycleRegistry(this)
    private val controller = SavedStateRegistryController.create(this)
    private val store = ViewModelStore()
    override val lifecycle: Lifecycle get() = registry
    override val savedStateRegistry: SavedStateRegistry get() = controller.savedStateRegistry
    override val viewModelStore: ViewModelStore get() = store

    fun start() {
        controller.performAttach()
        controller.performRestore(null)
        registry.currentState = Lifecycle.State.RESUMED
    }

    fun stop() {
        registry.currentState = Lifecycle.State.DESTROYED
        store.clear()
    }
}

object UsageFg {
    fun poll(ctx: Context) {
        try {
            val usm = ctx.getSystemService(UsageStatsManager::class.java)
            val now = System.currentTimeMillis()
            val ev = usm.queryEvents(now - 15_000L, now)
            val e = UsageEvents.Event()
            var last: String? = null
            while (ev.hasNextEvent()) {
                ev.getNextEvent(e)
                if (e.eventType == UsageEvents.Event.ACTIVITY_RESUMED) last = e.packageName
            }
            if (last != null) Fg.pkg = last
        } catch (ex: Exception) {
            Log.w("RedmiUsage", "poll failed", ex)
        }
    }
}

class OverlayService : Service() {

    companion object {
        const val ACTION_ENTER = "com.redmi.turbo.os.ENTER_GAME"
        const val ACTION_EXIT = "com.redmi.turbo.os.EXIT_GAME"
        @Volatile
        var running = false

        fun wanted(ctx: Context): Boolean =
            Settings.canDrawOverlays(ctx) &&
                (Cfg.b("mod_island") || Cfg.b("mod_backtap") || Cfg.f("warmth") > 0f || GameState.active)

        fun sync(ctx: Context) {
            val app = ctx.applicationContext
            Cfg.init(app)
            if (wanted(app)) {
                if (!running) ContextCompat.startForegroundService(app, Intent(app, OverlayService::class.java))
            } else if (running) {
                app.stopService(Intent(app, OverlayService::class.java))
            }
        }

        fun enterGame(ctx: Context, pkg: String) {
            val app = ctx.applicationContext
            ContextCompat.startForegroundService(
                app, Intent(app, OverlayService::class.java).setAction(ACTION_ENTER).putExtra("pkg", pkg)
            )
        }
    }

    private data class Flags(
        val island: Boolean, val sidebar: Boolean, val cross: Boolean, val dz: Boolean,
        val trig: Boolean, val warm: Boolean, val backtap: Boolean
    )

    private lateinit var wm: WindowManager
    private val owner = OverlayOwner()
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)
    private val views = HashMap<String, View>()
    private val params = HashMap<String, WindowManager.LayoutParams>()
    private var motionHeld = false
    private var fpsHeld = false
    private var exitJob: Job? = null

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        running = true
        Cfg.init(this)
        Fonts.load(this)
        owner.start()
        wm = getSystemService(WindowManager::class.java)
        val nm = getSystemService(NotificationManager::class.java)
        nm.createNotificationChannel(
            NotificationChannel("redmi_os", "REDMI OS engine", NotificationManager.IMPORTANCE_MIN)
        )
        val n = NotificationCompat.Builder(this, "redmi_os")
            .setSmallIcon(android.R.drawable.ic_menu_info_details)
            .setContentTitle("REDMI OS engine active")
            .setOngoing(true)
            .build()
        ServiceCompat.startForeground(
            this, 4107, n,
            if (Build.VERSION.SDK_INT >= 34) ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE else 0
        )
        Telemetry.acquire(this, false)

        MotionHub.onDoubleTap = {
            if (Cfg.i("bt_action") == 0) {
                if (!RedmiAccessibilityService.screenshot()) toast(this, "Enable the REDMI accessibility service for screenshots")
            } else {
                startActivity(
                    Intent(this, MainActivity::class.java)
                        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP)
                        .putExtra("open_games", true)
                )
            }
        }

        scope.launch {
            snapshotFlow {
                Flags(
                    Cfg.b("mod_island"),
                    GameState.active && Cfg.b("mod_gamespace"),
                    GameState.active && Cfg.b("ch_on"),
                    GameState.active && Cfg.b("dz_on"),
                    GameState.active && Cfg.b("trig_on"),
                    Cfg.f("warmth") > 0f,
                    Cfg.b("mod_backtap")
                )
            }.distinctUntilChanged().collect { applyFlags(it) }
        }
        scope.launch {
            snapshotFlow { listOf(Cfg.i("isl_x"), Cfg.i("isl_y"), Cfg.i("ch_x"), Cfg.i("ch_y"), Cfg.i("dz_w")) }
                .distinctUntilChanged()
                .collect { updatePositions() }
        }
        scope.launch {
            snapshotFlow { Fg.pkg }.distinctUntilChanged().collect { p ->
                val ignore = p.isEmpty() || p == packageName || p == "com.android.systemui" || p == "android"
                if (GameState.active && !ignore && p != GameState.pkg) {
                    exitJob?.cancel()
                    exitJob = launch {
                        delay(2500)
                        if (Fg.pkg != GameState.pkg) GameState.exit(this@OverlayService)
                    }
                } else if (p == GameState.pkg) {
                    exitJob?.cancel()
                }
            }
        }
        scope.launch {
            while (isActive) {
                if (RedmiAccessibilityService.instance == null && Perms.usage(this@OverlayService)) {
                    UsageFg.poll(this@OverlayService)
                }
                delay(2000)
            }
        }
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            ACTION_ENTER -> GameState.enter(this, intent.getStringExtra("pkg") ?: "")
            ACTION_EXIT -> GameState.exit(this)
        }
        return START_STICKY
    }

    private fun dp(v: Float): Int = (v * resources.displayMetrics.density).roundToInt()

    private fun lp(w: Int, h: Int, gravity: Int, touchable: Boolean, x: Int = 0, y: Int = 0): WindowManager.LayoutParams {
        val flags = WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or
            WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL or
            WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN or
            WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS or
            (if (touchable) 0 else WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE)
        return WindowManager.LayoutParams(
            w, h, WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY, flags, PixelFormat.TRANSLUCENT
        ).apply {
            this.gravity = gravity
            this.x = x
            this.y = y
            layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_ALWAYS
        }
    }

    private fun compose(content: @androidx.compose.runtime.Composable () -> Unit): ComposeView {
        val v = ComposeView(this)
        v.setViewTreeLifecycleOwner(owner)
        v.setViewTreeViewModelStoreOwner(owner)
        v.setViewTreeSavedStateRegistryOwner(owner)
        v.setContent { RedmiTheme { content() } }
        return v
    }

    private fun ensure(name: String, wanted: Boolean, build: () -> Pair<View, WindowManager.LayoutParams>) {
        val cur = views[name]
        if (wanted && cur == null) {
            try {
                val (v, p) = build()
                wm.addView(v, p)
                views[name] = v
                params[name] = p
            } catch (e: Exception) {
                Log.w("RedmiOverlay", "add $name failed", e)
            }
        } else if (!wanted && cur != null) {
            try {
                wm.removeView(cur)
            } catch (e: Exception) {
                Log.w("RedmiOverlay", "remove $name failed", e)
            }
            views.remove(name)
            params.remove(name)
        }
    }

    private fun applyFlags(f: Flags) {
        val can = Settings.canDrawOverlays(this)
        val match = WindowManager.LayoutParams.MATCH_PARENT
        val wrap = WindowManager.LayoutParams.WRAP_CONTENT
        ensure("island", can && f.island) {
            compose { IslandUi() } to lp(wrap, wrap, Gravity.TOP or Gravity.CENTER_HORIZONTAL, true, dp(Cfg.f("isl_x")), dp(Cfg.f("isl_y")))
        }
        ensure("sidebar", can && f.sidebar) {
            compose { GameSidebar() } to lp(wrap, wrap, Gravity.START or Gravity.CENTER_VERTICAL, true, 0, 0)
        }
        ensure("cross", can && f.cross) {
            compose { CrosshairShape(Cfg.f("ch_size").dp) } to lp(wrap, wrap, Gravity.CENTER, false, dp(Cfg.f("ch_x")), dp(Cfg.f("ch_y")))
        }
        ensure("dzl", can && f.dz) {
            compose { DeadZoneStrip() } to lp(dp(Cfg.f("dz_w")), match, Gravity.START, true)
        }
        ensure("dzr", can && f.dz) {
            compose { DeadZoneStrip() } to lp(dp(Cfg.f("dz_w")), match, Gravity.END, true)
        }
        ensure("trigl", can && f.trig) {
            compose { TriggerPad(true) } to lp(dp(72f), dp(72f), Gravity.TOP or Gravity.START, true, dp(8f), dp(8f))
        }
        ensure("trigr", can && f.trig) {
            compose { TriggerPad(false) } to lp(dp(72f), dp(72f), Gravity.TOP or Gravity.END, true, dp(8f), dp(8f))
        }
        ensure("warm", can && f.warm) {
            compose { WarmthLayer() } to lp(match, match, Gravity.TOP or Gravity.START, false)
        }

        if (f.backtap && !motionHeld) {
            MotionHub.acquire(this)
            motionHeld = true
        } else if (!f.backtap && motionHeld) {
            MotionHub.release()
            motionHeld = false
        }
        val wantFps = f.sidebar
        if (wantFps && !fpsHeld) {
            Telemetry.acquire(this, true)
            fpsHeld = true
        } else if (!wantFps && fpsHeld) {
            Telemetry.release(true)
            fpsHeld = false
        }
        if (views.isEmpty() && !f.backtap && !GameState.active) stopSelf()
    }

    private fun updatePositions() {
        fun upd(name: String, block: (WindowManager.LayoutParams) -> Unit) {
            val v = views[name] ?: return
            val p = params[name] ?: return
            block(p)
            try {
                wm.updateViewLayout(v, p)
            } catch (e: Exception) {
                Log.w("RedmiOverlay", "update $name failed", e)
            }
        }
        upd("island") { it.x = dp(Cfg.f("isl_x")); it.y = dp(Cfg.f("isl_y")) }
        upd("cross") { it.x = dp(Cfg.f("ch_x")); it.y = dp(Cfg.f("ch_y")) }
        upd("dzl") { it.width = dp(Cfg.f("dz_w")) }
        upd("dzr") { it.width = dp(Cfg.f("dz_w")) }
    }

    override fun onDestroy() {
        scope.cancel()
        for ((_, v) in views) {
            try {
                wm.removeView(v)
            } catch (e: Exception) {
                Log.w("RedmiOverlay", "remove failed", e)
            }
        }
        views.clear()
        params.clear()
        if (motionHeld) MotionHub.release()
        if (fpsHeld) Telemetry.release(true)
        Telemetry.release(false)
        MotionHub.onDoubleTap = null
        if (GameState.active) GameState.exit(this)
        owner.stop()
        running = false
        super.onDestroy()
    }
}
