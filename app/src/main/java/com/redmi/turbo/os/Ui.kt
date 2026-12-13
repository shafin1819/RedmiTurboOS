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



val Obsidian = Color(0xFF050505)
val Glass = Color(0xFF141414).copy(alpha = 0.82f)
val Hairline = Color(0xFF2B2B2B)
val Crimson = Color(0xFFE60026)
val CrimsonHot = Color(0xFFFF4D63)
val TextDim = Color(0xFF9A9A9A)

/** Apple-style spring used for every morph, folder, sheet and pager snap. */
fun <T> iosSpring() = spring<T>(dampingRatio = 0.78f, stiffness = 380f)

fun Modifier.glass(shape: Shape = RoundedCornerShape(20.dp), accent: Boolean = false): Modifier =
    this.background(Glass, shape)
        .border(0.5.dp, if (accent) Crimson else Hairline, shape)
        .clip(shape)

fun View.tap(kind: Int = HapticFeedbackConstants.CLOCK_TICK) {
    if (Cfg.b("perf_taptic")) performHapticFeedback(kind)
}

fun f1(v: Float): String = String.format(Locale.US, "%.1f", v)

fun toast(ctx: Context, s: String) = Toast.makeText(ctx, s, Toast.LENGTH_SHORT).show()

fun Context.safeStart(i: Intent) {
    try {
        startActivity(i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    } catch (e: Exception) {
        toast(this, "Cannot open this settings page on this build")
    }
}

@Composable
fun RedmiTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = darkColorScheme(
            primary = Crimson, onPrimary = Color.White, background = Obsidian,
            surface = Obsidian, onSurface = Color.White, secondary = CrimsonHot
        )
    ) {
        CompositionLocalProvider(LocalContentColor provides Color.White) { content() }
    }
}

@Composable
fun RText(
    text: String,
    modifier: Modifier = Modifier,
    size: TextUnit = 14.sp,
    color: Color = Color.White,
    weight: FontWeight = FontWeight.Normal,
    maxLines: Int = Int.MAX_VALUE,
    spacing: TextUnit = TextUnit.Unspecified,
    align: TextAlign? = null
) {
    Text(
        text = text, modifier = modifier, color = color, fontSize = size, fontWeight = weight,
        fontFamily = Fonts.current(), letterSpacing = spacing, textAlign = align,
        overflow = TextOverflow.Ellipsis, maxLines = maxLines
    )
}

@Composable
fun PillButton(label: String, accent: Boolean = false, onClick: () -> Unit) {
    Box(
        Modifier
            .clip(RoundedCornerShape(50))
            .background(if (accent) Crimson else Glass)
            .border(0.5.dp, if (accent) Crimson else Hairline, RoundedCornerShape(50))
            .clickable { onClick() }
            .padding(horizontal = 16.dp, vertical = 9.dp),
        contentAlignment = Alignment.Center
    ) { RText(label, size = 12.sp, weight = FontWeight.SemiBold, spacing = 1.sp) }
}

@Composable
fun Chip(label: String, selected: Boolean, onClick: () -> Unit) {
    Box(
        Modifier
            .clip(RoundedCornerShape(50))
            .background(if (selected) Crimson else Color(0xFF1B1B1B))
            .border(0.5.dp, if (selected) Crimson else Hairline, RoundedCornerShape(50))
            .clickable { onClick() }
            .padding(horizontal = 14.dp, vertical = 8.dp)
    ) { RText(label, size = 12.sp, weight = if (selected) FontWeight.SemiBold else FontWeight.Normal) }
}

@Composable
fun IntChips(key: String, options: List<String>) {
    Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        options.forEachIndexed { i, o -> Chip(o, Cfg.i(key) == i) { Cfg.put(key, i) } }
    }
}

@Composable
fun StrChips(key: String, options: List<Pair<String, String>>) {
    Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        options.forEach { (value, label) -> Chip(label, Cfg.s(key) == value) { Cfg.put(key, value) } }
    }
}

@Composable
fun SettingSwitch(title: String, key: String, sub: String? = null) {
    Row(Modifier.fillMaxWidth().padding(vertical = 5.dp), verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) {
            RText(title, size = 14.sp)
            if (sub != null) RText(sub, size = 11.sp, color = TextDim)
        }
        Switch(
            checked = Cfg.b(key), onCheckedChange = { Cfg.put(key, it) },
            colors = SwitchDefaults.colors(
                checkedTrackColor = Crimson, checkedThumbColor = Color.White,
                uncheckedTrackColor = Color(0xFF1B1B1B), uncheckedThumbColor = TextDim,
                uncheckedBorderColor = Hairline
            )
        )
    }
}

@Composable
fun SettingSlider(title: String, key: String, range: ClosedFloatingPointRange<Float>, unit: String = "", decimals: Int = 0) {
    val v = Cfg.f(key).coerceIn(range.start, range.endInclusive)
    Column(Modifier.fillMaxWidth()) {
        Row {
            RText(title, Modifier.weight(1f), 13.sp)
            RText(String.format(Locale.US, "%." + decimals + "f", v) + unit, size = 12.sp, color = TextDim)
        }
        Slider(
            value = v,
            onValueChange = { if (decimals == 0) Cfg.put(key, it.roundToInt()) else Cfg.put(key, it) },
            valueRange = range,
            colors = SliderDefaults.colors(
                thumbColor = Crimson, activeTrackColor = Crimson, inactiveTrackColor = Hairline
            )
        )
    }
}

@Composable
fun SectionCard(title: String, content: @Composable ColumnScope.() -> Unit) {
    Column(
        Modifier.fillMaxWidth().glass(RoundedCornerShape(22.dp)).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        RText(title.uppercase(), size = 11.sp, color = Crimson, weight = FontWeight.Bold, spacing = 2.sp)
        content()
    }
}

@Composable
fun LineGraph(values: List<Float>, modifier: Modifier = Modifier, color: Color = Crimson, maxV: Float = 100f) {
    Canvas(modifier) {
        drawLine(Hairline, Offset(0f, size.height - 1f), Offset(size.width, size.height - 1f), 1f)
        if (values.size < 2) return@Canvas
        val path = Path()
        values.forEachIndexed { i, v ->
            val x = size.width * i / (values.size - 1)
            val y = size.height * (1f - (v / maxV).coerceIn(0f, 1f))
            if (i == 0) path.moveTo(x, y) else path.lineTo(x, y)
        }
        drawPath(path, color, style = Stroke(2.dp.toPx()))
    }
}

fun crosshairColor(i: Int): Color = when (i) {
    1 -> Color.White
    2 -> Color(0xFF3DDC84)
    3 -> Color(0xFFFFD60A)
    else -> Crimson
}

@Composable
fun CrosshairShape(box: Dp) {
    val col = crosshairColor(Cfg.i("ch_color"))
    val shape = Cfg.i("ch_shape")
    Canvas(Modifier.size(box)) {
        val c = center
        val r = this.size.minDimension / 2f
        val sw = 2.dp.toPx()
        when (shape) {
            0 -> drawCircle(col, r * 0.18f, c)
            1 -> {
                drawLine(col, Offset(c.x - r, c.y), Offset(c.x - r * 0.25f, c.y), sw)
                drawLine(col, Offset(c.x + r * 0.25f, c.y), Offset(c.x + r, c.y), sw)
                drawLine(col, Offset(c.x, c.y - r), Offset(c.x, c.y - r * 0.25f), sw)
                drawLine(col, Offset(c.x, c.y + r * 0.25f), Offset(c.x, c.y + r), sw)
            }
            else -> {
                drawCircle(col, r * 0.9f, c, style = Stroke(sw))
                drawCircle(col, r * 0.08f, c)
            }
        }
    }
}

@Composable
fun CrosshairStudio() {
    SettingSwitch("Crosshair overlay", "ch_on", "Drawn over the game while Game Space is active")
    IntChips("ch_shape", listOf("Dot", "Cross", "Ring"))
    IntChips("ch_color", listOf("Crimson", "White", "Green", "Yellow"))
    SettingSlider("Size", "ch_size", 12f..96f, "dp")
    SettingSlider("Offset X", "ch_x", -240f..240f, "dp")
    SettingSlider("Offset Y", "ch_y", -320f..320f, "dp")
}

@Composable
fun DeadZoneControls() {
    SettingSwitch("Mistouch edge dead-zone shield", "dz_on", "Touch-absorbing strips on both screen edges")
    SettingSlider("Dead-zone width", "dz_w", 8f..64f, "dp")
}

@Composable
fun TriggerControls() {
    SettingSwitch(
        "Virtual shoulder triggers", "trig_on",
        "Two corner pads that tap the mapped screen point via the accessibility service. Positions are uncalibrated - set them per game."
    )
    SettingSlider("Left trigger target X", "trig_l_x", 0f..1f, "", 2)
    SettingSlider("Left trigger target Y", "trig_l_y", 0f..1f, "", 2)
    SettingSlider("Right trigger target X", "trig_r_x", 0f..1f, "", 2)
    SettingSlider("Right trigger target Y", "trig_r_y", 0f..1f, "", 2)
}
