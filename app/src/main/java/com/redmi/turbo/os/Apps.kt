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

import androidx.compose.ui.draw.clip


class AppEntry(val pkg: String, val label: String, val category: Int)

class RectHolder {
    var r: Rect = Rect.Zero
}

object Apps {
    var list by mutableStateOf<List<AppEntry>>(emptyList())
    private val cache = java.util.concurrent.ConcurrentHashMap<String, ImageBitmap>()

    fun reload(ctx: Context) {
        val pm = ctx.packageManager
        val q = Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER)
        val out = pm.queryIntentActivities(q, 0)
            .filter { it.activityInfo.packageName != ctx.packageName }
            .map { AppEntry(it.activityInfo.packageName, it.loadLabel(pm).toString(), it.activityInfo.applicationInfo.category) }
            .distinctBy { it.pkg }
            .sortedBy { it.label.lowercase() }
        cache.keys.retainAll(out.map { it.pkg }.toSet())
        list = out
    }

    fun visible(): List<AppEntry> = list.filter { !Cfg.b("vault:" + it.pkg) }

    fun name(a: AppEntry): String = Cfg.s("name:" + a.pkg).ifBlank { a.label }

    suspend fun icon(ctx: Context, pkg: String): ImageBitmap? {
        cache[pkg]?.let { return it }
        return withContext(Dispatchers.IO) {
            try {
                val d = ctx.packageManager.getApplicationIcon(pkg)
                val bmp = androidx.core.graphics.drawable.toBitmap(d, 144, 144).asImageBitmap()
                cache[pkg] = bmp
                bmp
            } catch (e: Exception) {
                null
            }
        }
    }
}

fun categoryName(c: Int): String = when (c) {
    android.content.pm.ApplicationInfo.CATEGORY_GAME -> "Games"
    android.content.pm.ApplicationInfo.CATEGORY_AUDIO, android.content.pm.ApplicationInfo.CATEGORY_VIDEO -> "Media"
    android.content.pm.ApplicationInfo.CATEGORY_IMAGE -> "Photo"
    android.content.pm.ApplicationInfo.CATEGORY_SOCIAL -> "Social"
    android.content.pm.ApplicationInfo.CATEGORY_NEWS -> "News"
    android.content.pm.ApplicationInfo.CATEGORY_MAPS -> "Maps"
    android.content.pm.ApplicationInfo.CATEGORY_PRODUCTIVITY -> "Productivity"
    else -> "Other"
}

@OptIn(ExperimentalFoundationApi::class)
@Composable
fun AppIcon(
    app: AppEntry,
    modifier: Modifier = Modifier,
    size: Dp = 60.dp,
    showLabel: Boolean = true,
    onLongClick: () -> Unit = {},
    onOpen: (Rect) -> Unit
) {
    val ctx = LocalContext.current
    val bmp by produceState<ImageBitmap?>(null, app.pkg) { value = Apps.icon(ctx, app.pkg) }
    val holder = remember { RectHolder() }
    val src = remember { MutableInteractionSource() }
    val pressed by src.collectIsPressedAsState()
    val press by animateFloatAsState(if (pressed) 0.88f else 1f, iosSpring(), label = "press")
    val tint = Cfg.i("icon_tint")
    val shape = RoundedCornerShape((Cfg.f("icon_radius") * 100f).toInt().coerceIn(0, 50))
    val box = (size.value * Cfg.f("icon_scale")).dp
    val filter: ColorFilter? = when (tint) {
        1 -> ColorFilter.colorMatrix(ColorMatrix().apply { setToSaturation(0f) })
        2 -> ColorFilter.tint(Crimson, BlendMode.Modulate)
        else -> null
    }
    Column(
        modifier
            .onGloballyPositioned { holder.r = it.boundsInRoot() }
            .graphicsLayer { scaleX = press; scaleY = press }
            .combinedClickable(
                interactionSource = src, indication = null,
                onClick = { onOpen(holder.r) }, onLongClick = onLongClick
            ),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Box(
            Modifier
                .size(box)
                .clip(shape)
                .background(
                    when (tint) {
                        1 -> Color(0xFF101010)
                        2 -> Color(0xFF1A0006)
                        3 -> Color.White.copy(alpha = 0.10f)
                        else -> Color.Transparent
                    }
                )
                .then(if (tint != 0) Modifier.border(0.5.dp, if (tint == 2) Crimson else Hairline, shape) else Modifier),
            contentAlignment = Alignment.Center
        ) {
            bmp?.let {
                Image(
                    bitmap = it, contentDescription = null,
                    modifier = Modifier.fillMaxSize().padding(if (tint == 0) 0.dp else 6.dp),
                    colorFilter = filter, alpha = if (tint == 3) 0.9f else 1f
                )
            }
        }
        if (showLabel && !Cfg.b("hide_labels")) {
            Spacer(Modifier.height(5.dp))
            RText(Apps.name(app), size = 11.sp, maxLines = 1, align = TextAlign.Center)
        }
    }
}

class MorphState(val rect: Rect, val pkg: String, val label: String)

object Nav {
    var screen by mutableIntStateOf(0)
    var resume by mutableIntStateOf(0)
    var vaultOpen by mutableStateOf(false)
    var menuApp by mutableStateOf<AppEntry?>(null)
    var folderOpen by mutableStateOf(false)
    var gameBoot by mutableStateOf<String?>(null)
    var showGames by mutableStateOf(false)
    var morph by mutableStateOf<MorphState?>(null)
    val morphP = Animatable(0f)

    fun closeAll() {
        screen = 0
        vaultOpen = false
        menuApp = null
        folderOpen = false
        showGames = false
    }
}

object Launch {
    fun pkg(ctx: Context, pkg: String): Boolean {
        val i = ctx.packageManager.getLaunchIntentForPackage(pkg) ?: return false
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_RESET_TASK_IF_NEEDED)
        return try {
            ctx.startActivity(i)
            true
        } catch (e: Exception) {
            false
        }
    }

    fun app(ctx: Context, scope: CoroutineScope, view: View, app: AppEntry, rect: Rect?) {
        view.tap(HapticFeedbackConstants.CONFIRM)
        if (Cfg.b("mod_gamespace") && Cfg.b("game:" + app.pkg)) {
            Nav.gameBoot = app.pkg
            return
        }
        if (rect == null || rect == Rect.Zero) {
            if (!pkg(ctx, app.pkg)) toast(ctx, "Cannot launch " + Apps.name(app))
            return
        }
        Nav.morph = MorphState(rect, app.pkg, Apps.name(app))
        scope.launch {
            Nav.morphP.snapTo(0f)
            Nav.morphP.animateTo(1f, iosSpring())
            if (!pkg(ctx, app.pkg)) {
                toast(ctx, "Cannot launch " + Apps.name(app))
                Nav.morphP.animateTo(0f, iosSpring())
                Nav.morph = null
            }
        }
    }
}

object Vault {
    private var busy = false

    fun prompt(act: FragmentActivity, onOk: () -> Unit) {
        if (busy) return
        val can = androidx.biometric.BiometricManager.from(act)
            .canAuthenticate(androidx.biometric.BiometricManager.Authenticators.BIOMETRIC_STRONG)
        if (can != androidx.biometric.BiometricManager.BIOMETRIC_SUCCESS) {
            toast(act, "Fingerprint not available or not enrolled")
            return
        }
        busy = true
        val cb = object : androidx.biometric.BiometricPrompt.AuthenticationCallback() {
            override fun onAuthenticationSucceeded(result: androidx.biometric.BiometricPrompt.AuthenticationResult) {
                busy = false
                onOk()
            }

            override fun onAuthenticationError(errorCode: Int, errString: CharSequence) {
                busy = false
            }
        }
        val info = androidx.biometric.BiometricPrompt.PromptInfo.Builder()
            .setTitle("REDMI App Vault")
            .setSubtitle("Fingerprint required")
            .setNegativeButtonText("Cancel")
            .setAllowedAuthenticators(androidx.biometric.BiometricManager.Authenticators.BIOMETRIC_STRONG)
            .build()
        androidx.biometric.BiometricPrompt(act, androidx.core.content.ContextCompat.getMainExecutor(act), cb)
            .authenticate(info)
    }
}

fun dockPackages(ctx: Context, apps: List<AppEntry>): List<String> {
    val chosen = Cfg.s("dock").split(',').filter { it.isNotBlank() && apps.any { a -> a.pkg == it } }
    if (chosen.isNotEmpty()) return chosen.take(4)
    val probes = listOf(
        Intent(Intent.ACTION_DIAL),
        Intent(Intent.ACTION_VIEW, Uri.parse("sms:")),
        Intent(Intent.ACTION_VIEW, Uri.parse("https://example.com")),
        Intent(android.provider.MediaStore.INTENT_ACTION_STILL_IMAGE_CAMERA)
    )
    val out = LinkedHashSet<String>()
    for (i in probes) {
        val p = ctx.packageManager.resolveActivity(i, android.content.pm.PackageManager.MATCH_DEFAULT_ONLY)?.activityInfo?.packageName
        if (p != null && apps.any { it.pkg == p }) out.add(p)
    }
    for (a in apps) {
        if (out.size >= 4) break
        out.add(a.pkg)
    }
    return out.take(4)
}

fun toggleDock(ctx: Context, apps: List<AppEntry>, pkg: String) {
    val cur = dockPackages(ctx, apps).toMutableList()
    if (pkg in cur) {
        cur.remove(pkg)
    } else {
        cur.add(pkg)
        while (cur.size > 4) cur.removeAt(0)
    }
    Cfg.put("dock", cur.joinToString(","))
}


private fun android.graphics.drawable.Drawable.toBitmap(): android.graphics.Bitmap {
    if (this is android.graphics.drawable.BitmapDrawable && bitmap != null) return bitmap
    val bmp = android.graphics.Bitmap.createBitmap(intrinsicWidth.coerceAtLeast(1), intrinsicHeight.coerceAtLeast(1), android.graphics.Bitmap.Config.ARGB_8888)
    val canvas = android.graphics.Canvas(bmp)
    setBounds(0, 0, canvas.width, canvas.height)
    draw(canvas)
    return bmp
}
