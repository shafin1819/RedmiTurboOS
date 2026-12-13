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



/**
 * Geometric REDMI wordmark built from polygons (x,y pairs in a 10-unit-high grid).
 * NOTE: this is a hand-built geometric reconstruction (disconnected E middle bar, chamfered cuts).
 * It was not traced from the reference PNGs. To match the official glyphs exactly, edit only
 * the polygon tables below; every other part of the app uses [drawWordmark].
 */
object LogoGeometry {
    const val HEIGHT = 10f
    const val GAP = 2.4f

    private val R = listOf(
        floatArrayOf(0f, 0f, 2.4f, 0f, 2.4f, 10f, 0f, 10f),
        floatArrayOf(2.4f, 0f, 6f, 0f, 8f, 2f, 8f, 4.4f, 5.6f, 4.4f, 5.6f, 2.4f, 2.4f, 2.4f),
        floatArrayOf(2.4f, 4f, 7.2f, 4f, 6f, 6.4f, 2.4f, 6.4f),
        floatArrayOf(4f, 6.4f, 6.6f, 6.4f, 8f, 10f, 5.2f, 10f)
    )
    private val E = listOf(
        floatArrayOf(0f, 0f, 2.4f, 0f, 2.4f, 10f, 0f, 10f),
        floatArrayOf(2.4f, 0f, 7f, 0f, 8f, 1f, 8f, 2.4f, 2.4f, 2.4f),
        floatArrayOf(3.8f, 3.9f, 7.2f, 3.9f, 7.2f, 6.1f, 3.8f, 6.1f),
        floatArrayOf(2.4f, 7.6f, 8f, 7.6f, 8f, 10f, 2.4f, 10f)
    )
    private val D = listOf(
        floatArrayOf(0f, 0f, 2.4f, 0f, 2.4f, 10f, 0f, 10f),
        floatArrayOf(
            2.4f, 0f, 5.4f, 0f, 8f, 2.6f, 8f, 7.4f, 5.4f, 10f, 2.4f, 10f, 2.4f, 7.6f,
            5f, 7.6f, 5.6f, 7f, 5.6f, 3f, 5f, 2.4f, 2.4f, 2.4f
        )
    )
    private val M = listOf(
        floatArrayOf(0f, 0f, 2.4f, 0f, 2.4f, 10f, 0f, 10f),
        floatArrayOf(8.6f, 0f, 11f, 0f, 11f, 10f, 8.6f, 10f),
        floatArrayOf(2.4f, 0f, 4.8f, 0f, 6.7f, 6.4f, 4.3f, 6.4f),
        floatArrayOf(8.6f, 0f, 6.2f, 0f, 4.3f, 6.4f, 6.7f, 6.4f)
    )
    private val I = listOf(
        floatArrayOf(0f, 0f, 2.4f, 0f, 2.4f, 10f, 0f, 10f)
    )

    val letters: List<Pair<Float, List<FloatArray>>> =
        listOf(8f to R, 8f to E, 8f to D, 11f to M, 2.4f to I)

    val totalWidth: Float =
        letters.sumOf { it.first.toDouble() }.toFloat() + GAP * (letters.size - 1)
}

fun DrawScope.drawWordmark(unit: Float, color: Color) {
    var x = 0f
    for ((w, polys) in LogoGeometry.letters) {
        for (p in polys) {
            val path = Path()
            path.moveTo((x + p[0]) * unit, p[1] * unit)
            var i = 2
            while (i < p.size) {
                path.lineTo((x + p[i]) * unit, p[i + 1] * unit)
                i += 2
            }
            path.close()
            drawPath(path, color)
        }
        x += w + LogoGeometry.GAP
    }
}

/** beam in 0..1 sweeps a diagonal crimson-white shimmer across the wordmark. */
@Composable
fun RedmiLogo(beam: Float, modifier: Modifier = Modifier, base: Color = Crimson) {
    Canvas(
        modifier
            .aspectRatio(LogoGeometry.totalWidth / LogoGeometry.HEIGHT)
            .graphicsLayer { compositingStrategy = CompositingStrategy.Offscreen }
    ) {
        val unit = size.width / LogoGeometry.totalWidth
        drawWordmark(unit, base)
        val h = size.height
        val skew = h * 0.5f
        val cx = lerp(-size.width * 0.2f, size.width * 1.2f, beam)
        val bw = size.width * 0.09f
        val band = Path().apply {
            moveTo(cx - bw + skew, 0f)
            lineTo(cx + bw + skew, 0f)
            lineTo(cx + bw - skew, h)
            lineTo(cx - bw - skew, h)
            close()
        }
        drawPath(
            band,
            Brush.horizontalGradient(
                listOf(Color.Transparent, Color(0xFFFFB3BE), Color.White, Color(0xFFFFB3BE), Color.Transparent),
                startX = cx - bw - skew, endX = cx + bw + skew
            ),
            blendMode = BlendMode.SrcAtop
        )
    }
}

@Composable
fun AnimatedRedmiLogo(modifier: Modifier = Modifier) {
    val t = rememberInfiniteTransition(label = "logoBeam")
    val b by t.animateFloat(
        0f, 1f,
        infiniteRepeatable(tween(2200, delayMillis = 2600, easing = FastOutSlowInEasing)),
        label = "beam"
    )
    RedmiLogo(b, modifier)
}

@Composable
fun CrimsonTurbine(rotation: Float, modifier: Modifier = Modifier) {
    Canvas(modifier) {
        val c = center
        val r = size.minDimension / 2f
        drawCircle(Hairline, r, c, style = Stroke(1.dp.toPx()))
        drawCircle(Crimson.copy(alpha = 0.35f), r * 0.96f, c, style = Stroke(1.dp.toPx()))
        rotate(rotation, c) {
            for (i in 0 until 12) {
                rotate(i * 30f, c) {
                    val p = Path().apply {
                        moveTo(c.x + r * 0.18f, c.y)
                        lineTo(c.x + r * 0.9f, c.y - r * 0.22f)
                        lineTo(c.x + r * 0.78f, c.y + r * 0.02f)
                        close()
                    }
                    drawPath(p, Crimson.copy(alpha = 0.55f))
                }
            }
        }
        drawCircle(Obsidian, r * 0.16f, c)
        drawCircle(Crimson, r * 0.16f, c, style = Stroke(2.dp.toPx()))
    }
}

/** App launch splash (gameSpace=false) and Game Space boot (gameSpace=true), with haptics synced to the beam. */
@Composable
fun RedmiBoot(gameSpace: Boolean, onFinished: () -> Unit) {
    val view = LocalView.current
    val beam = remember { Animatable(0f) }
    val appear = remember { Animatable(0f) }
    val spinT = rememberInfiniteTransition(label = "spin")
    val rot by spinT.animateFloat(
        0f, 360f,
        infiniteRepeatable(tween(if (gameSpace) 650 else 2400, easing = LinearEasing)),
        label = "rot"
    )
    val done by rememberUpdatedState(onFinished)

    LaunchedEffect(Unit) {
        view.tap(HapticFeedbackConstants.LONG_PRESS)
        coroutineScope {
            launch { appear.animateTo(1f, tween(350)) }
            launch {
                delay(150)
                beam.animateTo(1f, tween(if (gameSpace) 1500 else 1150, easing = FastOutSlowInEasing))
            }
            launch {
                delay(520)
                repeat(6) {
                    view.tap(HapticFeedbackConstants.CLOCK_TICK)
                    delay(95)
                }
            }
        }
        view.tap(HapticFeedbackConstants.CONFIRM)
        delay(if (gameSpace) 350 else 200)
        done()
    }

    Box(
        Modifier
            .fillMaxSize()
            .background(Color.Black)
            .pointerInput(Unit) { detectTapGestures { } },
        contentAlignment = Alignment.Center
    ) {
        Canvas(Modifier.fillMaxSize()) {
            val w = size.width
            val h = size.height
            val cx = lerp(-w * 0.35f, w * 1.35f, beam.value)
            val skew = h * 0.42f
            val bw = w * 0.22f
            drawRect(
                Brush.radialGradient(
                    listOf(Crimson.copy(alpha = 0.20f * appear.value), Color.Transparent),
                    center = Offset(w * 0.15f, -h * 0.05f), radius = h * 0.9f
                )
            )
            val path = Path().apply {
                moveTo(cx - bw + skew, 0f)
                lineTo(cx + bw + skew, 0f)
                lineTo(cx + bw - skew, h)
                lineTo(cx - bw - skew, h)
                close()
            }
            drawPath(
                path,
                Brush.horizontalGradient(
                    listOf(
                        Color.Transparent, Crimson.copy(alpha = 0.12f), Color(0x55FFFFFF),
                        Crimson.copy(alpha = 0.12f), Color.Transparent
                    ),
                    startX = cx - bw - skew, endX = cx + bw + skew
                )
            )
        }
        if (gameSpace) {
            CrimsonTurbine(rot, Modifier.size(300.dp).alpha(0.55f * appear.value))
        }
        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            RedmiLogo(beam.value, Modifier.fillMaxWidth(0.62f))
            Spacer(Modifier.height(18.dp))
            RText(
                "当红不让", size = 15.sp, color = Color.White.copy(alpha = 0.8f * appear.value),
                spacing = 8.sp
            )
            if (gameSpace) {
                Spacer(Modifier.height(8.dp))
                RText("TURBO GAME SPACE", size = 11.sp, color = Crimson, spacing = 4.sp)
            }
        }
    }
}
