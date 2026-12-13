@file:OptIn(androidx.compose.foundation.ExperimentalFoundationApi::class)
package com.redmi.turbo.os

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.provider.Settings
import android.view.HapticFeedbackConstants
import android.view.View
import android.widget.Toast
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.*
import androidx.compose.animation.core.*
import androidx.compose.foundation.*
import androidx.compose.foundation.gestures.*
import androidx.compose.foundation.interaction.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.*
import androidx.compose.foundation.lazy.grid.*
import androidx.compose.foundation.pager.*
import androidx.compose.foundation.shape.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.*
import androidx.compose.ui.draw.*
import androidx.compose.ui.geometry.*
import androidx.compose.ui.graphics.*
import androidx.compose.ui.graphics.drawscope.*
import androidx.compose.ui.input.pointer.*
import androidx.compose.ui.layout.*
import androidx.compose.ui.platform.*
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.*
import androidx.compose.ui.unit.*
import androidx.core.graphics.drawable.toBitmap
import androidx.compose.ui.util.lerp
import androidx.fragment.app.FragmentActivity
import kotlinx.coroutines.*
import java.util.Locale
import kotlin.math.*

import android.content.ComponentName


class NotifItem(val key: String, val pkg: String, val title: String, val text: String, val time: Long)

object NotifHolder {
    var items by mutableStateOf<List<NotifItem>>(emptyList())
}

object MediaState {
    var title by mutableStateOf("")
    var playing by mutableStateOf(false)
}

object Fg {
    var pkg by mutableStateOf("")
}

/**
 * Live device stats. "fps" is the frame cadence delivered to THIS process by Choreographer
 * (display refresh as seen by our windows). It is NOT the frame rate of another app or game:
 * Android gives a normal app no way to read that without root/Shizuku.
 * CPU comes from /proc/stat, which Android blocks for apps on most builds -> shows n/a (-1).
 */
object Telemetry {
    var fps by mutableIntStateOf(0)
    var tempC by mutableFloatStateOf(0f)
    var ramPct by mutableIntStateOf(0)
    var cpuPct by mutableIntStateOf(-1)
    var batteryPct by mutableIntStateOf(0)
    var charging by mutableStateOf(false)
    var watts by mutableFloatStateOf(0f)
    var fpsHist by mutableStateOf<List<Float>>(emptyList())
    var tempHist by mutableStateOf<List<Float>>(emptyList())
    var ramHist by mutableStateOf<List<Float>>(emptyList())
    var cpuHist by mutableStateOf<List<Float>>(emptyList())

    private var refs = 0
    private var fpsRefs = 0
    private var job: Job? = null
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)
    private var frames = 0
    private var posted = false
    private var lastFpsT = 0L
    private var lastTotal = 0L
    private var lastIdle = 0L
    private var cpuPrimed = false

    private val cb = object : android.view.Choreographer.FrameCallback {
        override fun doFrame(frameTimeNanos: Long) {
            posted = false
            frames++
            if (fpsRefs > 0) {
                posted = true
                android.view.Choreographer.getInstance().postFrameCallback(this)
            }
        }
    }

    fun acquire(ctx: Context, withFps: Boolean = false) {
        val app = ctx.applicationContext
        refs++
        if (refs == 1) {
            job = scope.launch {
                while (isActive) {
                    sample(app)
                    delay(1000)
                }
            }
        }
        if (withFps) {
            fpsRefs++
            if (fpsRefs == 1 && !posted) {
                frames = 0
                lastFpsT = android.os.SystemClock.elapsedRealtime()
                posted = true
                android.view.Choreographer.getInstance().postFrameCallback(cb)
            }
        }
    }

    fun release(withFps: Boolean = false) {
        refs = max(0, refs - 1)
        if (withFps) fpsRefs = max(0, fpsRefs - 1)
        if (refs == 0) {
            job?.cancel()
            job = null
        }
    }

    private fun push(l: List<Float>, v: Float): List<Float> = (l + v).takeLast(60)

    private fun sample(ctx: Context) {
        val bi = ctx.registerReceiver(null, android.content.IntentFilter(Intent.ACTION_BATTERY_CHANGED))
        if (bi != null) {
            tempC = bi.getIntExtra(android.os.BatteryManager.EXTRA_TEMPERATURE, 0) / 10f
            val lvl = bi.getIntExtra(android.os.BatteryManager.EXTRA_LEVEL, -1)
            val scale = bi.getIntExtra(android.os.BatteryManager.EXTRA_SCALE, 100)
            batteryPct = if (lvl >= 0 && scale > 0) lvl * 100 / scale else 0
            charging = bi.getIntExtra(android.os.BatteryManager.EXTRA_PLUGGED, 0) != 0
            val mv = bi.getIntExtra(android.os.BatteryManager.EXTRA_VOLTAGE, 0)
            try {
                val bm = ctx.getSystemService(android.os.BatteryManager::class.java)
                val raw = abs(bm.getLongProperty(android.os.BatteryManager.BATTERY_PROPERTY_CURRENT_NOW))
                // Vendors report CURRENT_NOW in uA or mA; this threshold is a heuristic, verify on device.
                val amps = if (raw > 20_000L) raw / 1_000_000f else raw / 1_000f
                watts = if (charging) amps * mv / 1000f else 0f
            } catch (e: Exception) {
                watts = 0f
            }
        }
        val am = ctx.getSystemService(android.app.ActivityManager::class.java)
        val mi = android.app.ActivityManager.MemoryInfo()
        am.getMemoryInfo(mi)
        ramPct = if (mi.totalMem > 0) (100L * (mi.totalMem - mi.availMem) / mi.totalMem).toInt() else 0
        cpuPct = readCpu()

        if (fpsRefs > 0) {
            val now = android.os.SystemClock.elapsedRealtime()
            val dt = max(1L, now - lastFpsT)
            fps = (frames * 1000f / dt).roundToInt()
            frames = 0
            lastFpsT = now
        } else {
            fps = 0
        }
        fpsHist = push(fpsHist, fps.toFloat())
        tempHist = push(tempHist, tempC)
        ramHist = push(ramHist, ramPct.toFloat())
        cpuHist = push(cpuHist, max(0, cpuPct).toFloat())
        pollMedia(ctx)
    }

    private fun readCpu(): Int = try {
        java.io.File("/proc/stat").bufferedReader().use { r ->
            val p = r.readLine().trim().split(Regex("\\s+"))
            val v = p.drop(1).map { it.toLong() }
            val idle = v[3] + v[4]
            val total = v.sum()
            val dt = total - lastTotal
            val di = idle - lastIdle
            lastTotal = total
            lastIdle = idle
            if (!cpuPrimed) {
                cpuPrimed = true
                -1
            } else if (dt <= 0L) -1 else ((dt - di) * 100 / dt).toInt()
        }
    } catch (e: Exception) {
        -1
    }

    private fun pollMedia(ctx: Context) {
        if (!Perms.notifListener(ctx)) {
            MediaState.title = ""
            MediaState.playing = false
            return
        }
        try {
            val msm = ctx.getSystemService(android.media.session.MediaSessionManager::class.java)
            val sessions = msm.getActiveSessions(ComponentName(ctx, RedmiNotificationListener::class.java))
            val c = sessions.firstOrNull { it.playbackState?.state == android.media.session.PlaybackState.STATE_PLAYING }
                ?: sessions.firstOrNull()
            MediaState.title = c?.metadata?.getString(android.media.MediaMetadata.METADATA_KEY_TITLE) ?: ""
            MediaState.playing = c?.playbackState?.state == android.media.session.PlaybackState.STATE_PLAYING
        } catch (e: Exception) {
            MediaState.title = ""
            MediaState.playing = false
        }
    }
}

/**
 * Accelerometer/gyroscope hub: tilt for parallax and a double back-tap detector.
 * The back-tap threshold (bt_sens, m/s^2 on the high-passed Z axis) is UNCALIBRATED - tune on device.
 */
object MotionHub : android.hardware.SensorEventListener {
    var tiltX by mutableFloatStateOf(0f)
    var tiltY by mutableFloatStateOf(0f)
    var onDoubleTap: (() -> Unit)? = null

    private var consumers = 0
    private var sm: android.hardware.SensorManager? = null
    private val g = FloatArray(3)
    private var gyroMag = 0f
    private var lastTap = 0L
    private var lastEmit = 0L

    fun acquire(ctx: Context) {
        consumers++
        if (consumers == 1) {
            val m = ctx.applicationContext.getSystemService(android.hardware.SensorManager::class.java)
            sm = m
            m.getDefaultSensor(android.hardware.Sensor.TYPE_ACCELEROMETER)?.let {
                m.registerListener(this, it, android.hardware.SensorManager.SENSOR_DELAY_GAME)
            }
            m.getDefaultSensor(android.hardware.Sensor.TYPE_GYROSCOPE)?.let {
                m.registerListener(this, it, android.hardware.SensorManager.SENSOR_DELAY_GAME)
            }
        }
    }

    fun release() {
        consumers = max(0, consumers - 1)
        if (consumers == 0) {
            sm?.unregisterListener(this)
            sm = null
        }
    }

    override fun onSensorChanged(e: android.hardware.SensorEvent) {
        when (e.sensor.type) {
            android.hardware.Sensor.TYPE_GYROSCOPE ->
                gyroMag = sqrt(e.values[0] * e.values[0] + e.values[1] * e.values[1] + e.values[2] * e.values[2])
            android.hardware.Sensor.TYPE_ACCELEROMETER -> {
                for (i in 0..2) g[i] = 0.9f * g[i] + 0.1f * e.values[i]
                tiltX = (g[0] / 9.81f).coerceIn(-1f, 1f)
                tiltY = (g[1] / 9.81f).coerceIn(-1f, 1f)
                if (Cfg.b("mod_backtap")) {
                    val hx = e.values[0] - g[0]
                    val hy = e.values[1] - g[1]
                    val hz = e.values[2] - g[2]
                    val thr = Cfg.f("bt_sens")
                    if (abs(hz) > thr && abs(hz) > 1.3f * max(abs(hx), abs(hy)) && gyroMag < 3f) {
                        val now = android.os.SystemClock.elapsedRealtime()
                        if (now - lastEmit < 80L) return
                        lastEmit = now
                        if (now - lastTap in 120L..600L) {
                            lastTap = 0L
                            onDoubleTap?.invoke()
                        } else {
                            lastTap = now
                        }
                    }
                }
            }
        }
    }

    override fun onAccuracyChanged(sensor: android.hardware.Sensor?, accuracy: Int) {}
}
