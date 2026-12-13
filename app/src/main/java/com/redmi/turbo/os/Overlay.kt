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



object GameState {
    var active by mutableStateOf(false)
    var pkg by mutableStateOf("")
    var countdownEnd by mutableLongStateOf(0L)

    private var boosted = false
    private var prevMode = -1
    private var prevBright = -1
    private var prevFilter = -1

    fun enter(ctx: Context, p: String) {
        pkg = p
        active = true
        if (Cfg.b("boost_on")) setBoost(ctx, true)
    }

    fun exit(ctx: Context) {
        setBoost(ctx, false)
        countdownEnd = 0L
        active = false
        pkg = ""
    }

    /** Pre-Game Boost: brightness lock (needs "Modify system settings") + Do Not Disturb (needs policy access). */
    fun setBoost(ctx: Context, on: Boolean) {
        if (on && !boosted) {
            boosted = true
            if (Cfg.b("boost_bright") && Settings.System.canWrite(ctx)) {
                val cr = ctx.contentResolver
                prevMode = Settings.System.getInt(cr, Settings.System.SCREEN_BRIGHTNESS_MODE, -1)
                prevBright = Settings.System.getInt(cr, Settings.System.SCREEN_BRIGHTNESS, -1)
                Settings.System.putInt(cr, Settings.System.SCREEN_BRIGHTNESS_MODE, Settings.System.SCREEN_BRIGHTNESS_MODE_MANUAL)
                Settings.System.putInt(cr, Settings.System.SCREEN_BRIGHTNESS, Cfg.i("boost_level").coerceIn(1, 255))
            }
            if (Cfg.b("boost_dnd")) {
                val nm = ctx.getSystemService(android.app.NotificationManager::class.java)
                if (nm.isNotificationPolicyAccessGranted) {
                    prevFilter = nm.currentInterruptionFilter
                    nm.setInterruptionFilter(android.app.NotificationManager.INTERRUPTION_FILTER_PRIORITY)
                }
            }
        } else if (!on && boosted) {
            boosted = false
            if (prevBright >= 0 && Settings.System.canWrite(ctx)) {
                val cr = ctx.contentResolver
                if (prevMode >= 0) Settings.System.putInt(cr, Settings.System.SCREEN_BRIGHTNESS_MODE, prevMode)
                Settings.System.putInt(cr, Settings.System.SCREEN_BRIGHTNESS, prevBright)
            }
            if (prevFilter >= 0) {
                val nm = ctx.getSystemService(android.app.NotificationManager::class.java)
                if (nm.isNotificationPolicyAccessGranted) nm.setInterruptionFilter(prevFilter)
            }
            prevBright = -1
            prevMode = -1
            prevFilter = -1
        }
    }

    private fun avail(am: android.app.ActivityManager): Long {
        val mi = android.app.ActivityManager.MemoryInfo()
        am.getMemoryInfo(mi)
        return mi.availMem
    }

    /** Returns the change in available memory (bytes) after asking the system to kill cached background processes. */
    suspend fun cleanRam(ctx: Context): Long {
        val am = ctx.getSystemService(android.app.ActivityManager::class.java)
        val before = avail(am)
        val pm = ctx.packageManager
        val q = Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER)
        pm.queryIntentActivities(q, 0)
            .map { it.activityInfo.packageName }
            .distinct()
            .filter { it != ctx.packageName && it != pkg }
            .forEach { am.killBackgroundProcesses(it) }
        delay(900)
        return (avail(am) - before).coerceAtLeast(0L)
    }

    fun buzz(ctx: Context) {
        try {
            val vm = ctx.getSystemService(android.os.VibratorManager::class.java)
            vm.defaultVibrator.vibrate(
                android.os.VibrationEffect.createWaveform(longArrayOf(0, 200, 100, 200), -1)
            )
        } catch (e: Exception) {
            // vibration is best-effort
        }
    }
}

@Composable
fun Bars(active: Boolean, modifier: Modifier = Modifier) {
    val t = rememberInfiniteTransition(label = "bars")
    val hs = listOf(380, 520, 440, 610, 470).mapIndexed { i, d ->
        t.animateFloat(
            0.25f, 1f,
            infiniteRepeatable(tween(d, easing = FastOutSlowInEasing), RepeatMode.Reverse),
            label = "b" + i
        )
    }
    Row(modifier, horizontalArrangement = Arrangement.spacedBy(3.dp), verticalAlignment = Alignment.Bottom) {
        hs.forEach { s ->
            Box(
                Modifier
                    .width(4.dp)
                    .height((if (active) 22f * s.value else 5f).dp)
                    .clip(RoundedCornerShape(2.dp))
                    .background(Crimson)
            )
        }
    }
}

/** Dynamic Island pill. Visualizer bars are a synthetic animation (no audio capture), media title comes from MediaSession. */
@OptIn(ExperimentalFoundationApi::class)
@Composable
fun IslandUi() {
    var expanded by remember { mutableStateOf(false) }
    val baseW = Cfg.f("isl_w")
    val baseH = Cfg.f("isl_h")
    val gaming = GameState.active
    val charging = Telemetry.charging
    val pct = Telemetry.batteryPct
    val limitHit = charging && pct >= Cfg.i("isl_limit")
    val collapsedW = when {
        gaming -> max(baseW, 150f)
        charging -> max(baseW, 124f)
        else -> baseW
    }
    val w by animateDpAsState(if (expanded) 330.dp else collapsedW.dp, iosSpring(), label = "islW")
    val h by animateDpAsState(if (expanded) 148.dp else baseH.dp, iosSpring(), label = "islH")
    val shape = RoundedCornerShape((h / 2).coerceAtMost(34.dp))

    LaunchedEffect(expanded) {
        if (expanded) {
            delay(7000)
            expanded = false
        }
    }

    Box(
        Modifier
            .size(w, h)
            .clip(shape)
            .background(Color.Black)
            .border(0.5.dp, if (limitHit) Crimson else Hairline, shape)
            .combinedClickable(onClick = { expanded = !expanded }, onLongClick = { expanded = true }),
        contentAlignment = Alignment.Center
    ) {
        if (!expanded) {
            when {
                gaming -> RText(Telemetry.fps.toString() + " FPS  " + f1(Telemetry.tempC) + "C", size = 11.sp, weight = FontWeight.Medium)
                charging -> RText(
                    if (limitHit) "LIMIT " + pct + "%" else f1(Telemetry.watts) + "W  " + pct + "%",
                    size = 11.sp, color = if (limitHit) Crimson else Color.White, weight = FontWeight.Medium
                )
                else -> {}
            }
        } else {
            Column(Modifier.fillMaxSize().padding(14.dp), verticalArrangement = Arrangement.SpaceBetween) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        RText("NOW PLAYING", size = 9.sp, color = Crimson, spacing = 2.sp)
                        RText(
                            if (MediaState.title.isBlank()) "Nothing playing" else MediaState.title,
                            size = 14.sp, weight = FontWeight.SemiBold, maxLines = 1
                        )
                    }
                    Bars(MediaState.playing, Modifier.height(24.dp))
                }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    RText(
                        if (limitHit) "Charge limit " + Cfg.i("isl_limit") + "% reached"
                        else if (charging) "Charging " + pct + "% - about " + f1(Telemetry.watts) + " W (est.)"
                        else "Battery " + pct + "%",
                        Modifier.weight(1f), 12.sp,
                        if (limitHit) Crimson else TextDim
                    )
                }
                if (gaming) {
                    RText(
                        "GAME  " + Telemetry.fps + " FPS  " + f1(Telemetry.tempC) + "C  RAM " + Telemetry.ramPct + "%",
                        size = 12.sp, color = Color.White, weight = FontWeight.Medium
                    )
                }
            }
        }
    }
}

@Composable
private fun StatBar(label: String, value: String, pct: Float) {
    Column(Modifier.fillMaxWidth()) {
        Row {
            RText(label, Modifier.weight(1f), 11.sp, TextDim)
            RText(value, size = 11.sp)
        }
        Spacer(Modifier.height(3.dp))
        Box(Modifier.fillMaxWidth().height(4.dp).clip(RoundedCornerShape(2.dp)).background(Hairline)) {
            Box(Modifier.fillMaxWidth(pct.coerceIn(0f, 1f)).fillMaxHeight().background(Crimson))
        }
    }
}

@Composable
fun GameSidebar() {
    var open by remember { mutableStateOf(false) }
    Row(verticalAlignment = Alignment.CenterVertically) {
        AnimatedVisibility(
            visible = open,
            enter = slideInHorizontally(iosSpring<IntOffset>()) { -it } + fadeIn(),
            exit = slideOutHorizontally(iosSpring<IntOffset>()) { -it } + fadeOut()
        ) { GamePanel { open = false } }
        Box(
            Modifier
                .width(24.dp)
                .height(110.dp)
                .clip(RoundedCornerShape(topEnd = 10.dp, bottomEnd = 10.dp))
                .background(Crimson.copy(alpha = 0.85f))
                .clickable { open = !open }
        )
    }
}

@Composable
private fun GamePanel(onClose: () -> Unit) {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    var ramMsg by remember { mutableStateOf("") }
    var minutes by remember { mutableIntStateOf(10) }
    val remaining by produceState(0L, GameState.countdownEnd) {
        val e = GameState.countdownEnd
        if (e <= 0L) {
            value = 0L
        } else {
            while (true) {
                val r = e - System.currentTimeMillis()
                if (r <= 0L) {
                    value = 0L
                    GameState.countdownEnd = 0L
                    GameState.buzz(ctx)
                    break
                }
                value = r
                delay(500)
            }
        }
    }

    Column(
        Modifier
            .width(290.dp)
            .heightIn(max = 340.dp)
            .glass(RoundedCornerShape(topEnd = 18.dp, bottomEnd = 18.dp), accent = true)
            .verticalScroll(rememberScrollState())
            .padding(12.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            RText("GAME SPACE", Modifier.weight(1f), 12.sp, Crimson, FontWeight.Bold, spacing = 2.sp)
            if (remaining > 0L) {
                val s = (remaining / 1000L).toInt()
                RText(String.format(Locale.US, "%02d:%02d", s / 60, s % 60), size = 12.sp)
                Spacer(Modifier.width(8.dp))
            }
            PillButton("HIDE") { onClose() }
            Spacer(Modifier.width(4.dp))
            PillButton("EXIT") {
                GameState.exit(ctx)
                onClose()
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp), verticalAlignment = Alignment.CenterVertically) {
            Column {
                RText(Telemetry.fps.toString(), size = 30.sp, weight = FontWeight.Bold)
                RText("UI FPS", size = 9.sp, color = TextDim)
            }
            LineGraph(Telemetry.fpsHist, Modifier.weight(1f).height(40.dp), maxV = 120f)
        }
        StatBar("Battery temp", f1(Telemetry.tempC) + " C", Telemetry.tempC / 60f)
        StatBar("RAM", Telemetry.ramPct.toString() + "%", Telemetry.ramPct / 100f)
        StatBar("CPU", if (Telemetry.cpuPct < 0) "n/a" else Telemetry.cpuPct.toString() + "%", max(0, Telemetry.cpuPct) / 100f)

        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
            PillButton("CLEAN RAM", accent = true) {
                scope.launch {
                    val b = GameState.cleanRam(ctx)
                    ramMsg = "Available memory +" + (b / 1048576L) + " MB"
                }
            }
            if (ramMsg.isNotEmpty()) RText(ramMsg, size = 11.sp, color = TextDim)
        }

        Row(verticalAlignment = Alignment.CenterVertically) {
            RText("Pre-Game Boost", Modifier.weight(1f), 13.sp)
            Switch(
                checked = Cfg.b("boost_on"),
                onCheckedChange = {
                    Cfg.put("boost_on", it)
                    GameState.setBoost(ctx, it)
                },
                colors = SwitchDefaults.colors(checkedTrackColor = Crimson, checkedThumbColor = Color.White)
            )
        }
        CrosshairStudio()
        DeadZoneControls()
        TriggerControls()

        RText("COUNTDOWN", size = 10.sp, color = Crimson, spacing = 2.sp)
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
            PillButton("-") { minutes = max(1, minutes - 1) }
            RText(minutes.toString() + " min", size = 13.sp)
            PillButton("+") { minutes = min(180, minutes + 1) }
            PillButton(if (remaining > 0L) "STOP" else "START", accent = true) {
                GameState.countdownEnd =
                    if (remaining > 0L) 0L else System.currentTimeMillis() + minutes * 60_000L
            }
        }
    }
}

@Composable
fun DeadZoneStrip() {
    Box(Modifier.fillMaxSize().background(Crimson.copy(alpha = 0.04f)).pointerInput(Unit) { detectTapGestures { } })
}

/** Corner pad: while held, taps the configured screen point through the accessibility service every 90 ms. */
@Composable
fun TriggerPad(left: Boolean) {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    var down by remember { mutableStateOf(false) }
    Box(
        Modifier
            .fillMaxSize()
            .clip(RoundedCornerShape(16.dp))
            .background(if (down) Crimson.copy(alpha = 0.55f) else Crimson.copy(alpha = 0.18f))
            .border(0.5.dp, Crimson, RoundedCornerShape(16.dp))
            .pointerInput(left) {
                detectTapGestures(onPress = {
                    down = true
                    val dm = ctx.resources.displayMetrics
                    val x = (if (left) Cfg.f("trig_l_x") else Cfg.f("trig_r_x")) * dm.widthPixels
                    val y = (if (left) Cfg.f("trig_l_y") else Cfg.f("trig_r_y")) * dm.heightPixels
                    val job = scope.launch {
                        while (isActive) {
                            RedmiAccessibilityService.tap(x, y)
                            delay(90)
                        }
                    }
                    tryAwaitRelease()
                    job.cancel()
                    down = false
                })
            },
        contentAlignment = Alignment.Center
    ) { RText(if (left) "L" else "R", size = 18.sp, weight = FontWeight.Bold) }
}

@Composable
fun WarmthLayer() {
    Box(
        Modifier.fillMaxSize().background(
            Color(0xFFFF8F00).copy(alpha = (Cfg.f("warmth") * 0.35f).coerceIn(0f, 0.4f))
        )
    )
}
