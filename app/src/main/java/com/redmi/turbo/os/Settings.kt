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



object Perms {
    fun overlay(ctx: Context) = Settings.canDrawOverlays(ctx)

    fun accessibility(ctx: Context): Boolean {
        val s = Settings.Secure.getString(ctx.contentResolver, Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES) ?: return false
        val cn = android.content.ComponentName(ctx, RedmiAccessibilityService::class.java)
        return s.split(':').any { it.equals(cn.flattenToString(), true) || it.equals(cn.flattenToShortString(), true) }
    }

    fun notifListener(ctx: Context): Boolean =
        androidx.core.app.NotificationManagerCompat.getEnabledListenerPackages(ctx).contains(ctx.packageName)

    fun usage(ctx: Context): Boolean {
        val ops = ctx.getSystemService(android.app.AppOpsManager::class.java)
        return ops.unsafeCheckOpNoThrow(
            android.app.AppOpsManager.OPSTR_GET_USAGE_STATS, android.os.Process.myUid(), ctx.packageName
        ) == android.app.AppOpsManager.MODE_ALLOWED
    }

    fun battery(ctx: Context): Boolean =
        ctx.getSystemService(android.os.PowerManager::class.java).isIgnoringBatteryOptimizations(ctx.packageName)

    fun homeRole(ctx: Context): Boolean {
        val rm = ctx.getSystemService(android.app.role.RoleManager::class.java)
        return rm.isRoleHeld(android.app.role.RoleManager.ROLE_HOME)
    }

    fun writeSettings(ctx: Context) = Settings.System.canWrite(ctx)

    fun dnd(ctx: Context) =
        ctx.getSystemService(android.app.NotificationManager::class.java).isNotificationPolicyAccessGranted

    fun postNotifications(ctx: Context) =
        androidx.core.content.ContextCompat.checkSelfPermission(ctx, android.Manifest.permission.POST_NOTIFICATIONS) ==
            android.content.pm.PackageManager.PERMISSION_GRANTED

    fun fingerprint(ctx: Context) =
        androidx.biometric.BiometricManager.from(ctx)
            .canAuthenticate(androidx.biometric.BiometricManager.Authenticators.BIOMETRIC_STRONG) ==
            androidx.biometric.BiometricManager.BIOMETRIC_SUCCESS
}

private class PermItem(val title: String, val sub: String, val granted: Boolean, val label: String, val act: () -> Unit)

@Composable
private fun PermRow(item: PermItem) {
    Row(Modifier.fillMaxWidth().padding(vertical = 4.dp), verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) {
            RText(item.title, size = 14.sp)
            RText(item.sub, size = 11.sp, color = TextDim)
        }
        Spacer(Modifier.width(8.dp))
        Box(
            Modifier.clip(RoundedCornerShape(50))
                .background(if (item.granted) Color(0xFF1F2A1F) else Crimson)
                .padding(horizontal = 10.dp, vertical = 4.dp)
        ) {
            RText(if (item.granted) "GRANTED" else "MISSING", size = 10.sp, weight = FontWeight.Bold,
                color = if (item.granted) Color(0xFF3DDC84) else Color.White, spacing = 1.sp)
        }
        Spacer(Modifier.width(8.dp))
        PillButton(item.label) { item.act() }
    }
}

@Composable
private fun WizardCard() {
    val ctx = LocalContext.current
    val tick = Nav.resume
    val roleLauncher = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) { Nav.resume++ }
    val notifLauncher = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { Nav.resume++ }
    val pkgUri = Uri.parse("package:" + ctx.packageName)
    val items = remember(tick) {
        listOf(
            PermItem("Display over other apps", "Dynamic Island, Game Space, crosshair, warmth", Perms.overlay(ctx), "OPEN") {
                ctx.safeStart(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, pkgUri))
            },
            PermItem("Quick Screen Lock (No Restrictions)", "Enables Swipe-Up hardware lock without Restricted Settings",
                ctx.getSystemService(android.app.admin.DevicePolicyManager::class.java).isAdminActive(android.content.ComponentName(ctx, RedmiAdminReceiver::class.java)), "ENABLE") {
                val i = Intent(android.app.admin.DevicePolicyManager.ACTION_ADD_DEVICE_ADMIN)
                    .putExtra(android.app.admin.DevicePolicyManager.EXTRA_DEVICE_ADMIN, android.content.ComponentName(ctx, RedmiAdminReceiver::class.java))
                ctx.safeStart(i)
            },
            PermItem("Accessibility service", "Lock screen, screenshot, foreground game, trigger taps", Perms.accessibility(ctx), "OPEN") {
                ctx.safeStart(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))
            },
            PermItem("Notification access", "Lock screen stack, media title in the Island", Perms.notifListener(ctx), "OPEN") {
                ctx.safeStart(Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS))
            },
            PermItem("Usage access", "Fallback foreground-app detection", Perms.usage(ctx), "OPEN") {
                ctx.safeStart(Intent(Settings.ACTION_USAGE_ACCESS_SETTINGS))
            },
            PermItem("Unrestricted battery", "Keeps the overlay engine alive", Perms.battery(ctx), "OPEN") {
                try {
                    ctx.startActivity(
                        Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, pkgUri)
                            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    )
                } catch (e: Exception) {
                    ctx.safeStart(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, pkgUri))
                }
            },
            PermItem("Default home app", "Make REDMI OS your launcher", Perms.homeRole(ctx), "SET") {
                val rm = ctx.getSystemService(android.app.role.RoleManager::class.java)
                roleLauncher.launch(rm.createRequestRoleIntent(android.app.role.RoleManager.ROLE_HOME))
            },
            PermItem("Modify system settings", "System-wide brightness and Pre-Game Boost", Perms.writeSettings(ctx), "OPEN") {
                ctx.safeStart(Intent(Settings.ACTION_MANAGE_WRITE_SETTINGS, pkgUri))
            },
            PermItem("Do Not Disturb access", "Control Center DND tile, Pre-Game Boost", Perms.dnd(ctx), "OPEN") {
                ctx.safeStart(Intent(Settings.ACTION_NOTIFICATION_POLICY_ACCESS_SETTINGS))
            },
            PermItem("Post notifications", "Foreground service notice", Perms.postNotifications(ctx), "ALLOW") {
                notifLauncher.launch(android.Manifest.permission.POST_NOTIFICATIONS)
            },
            PermItem("Fingerprint", "App Vault unlock (enrol in system settings)", Perms.fingerprint(ctx), "OPEN") {
                ctx.safeStart(Intent(Settings.ACTION_SECURITY_SETTINGS))
            }
        )
    }
    SectionCard("HyperOS permission and health wizard") {
        val ok = items.count { it.granted }
        RText(ok.toString() + " of " + items.size + " ready", size = 12.sp, color = TextDim)
        Box(Modifier.fillMaxWidth().height(4.dp).clip(RoundedCornerShape(2.dp)).background(Hairline)) {
            Box(Modifier.fillMaxWidth(ok / items.size.toFloat()).fillMaxHeight().background(Crimson))
        }
        items.forEach { PermRow(it) }
        RText(
            "HyperOS also keeps its own Autostart and Battery saver switches in App info. Set Battery saver to No restrictions and enable Autostart there.",
            size = 11.sp, color = TextDim
        )
        PillButton("OPEN APP INFO") {
            ctx.safeStart(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, pkgUri))
        }
    }
}

@Composable
fun SettingsScreen() {
    val scroll = rememberScrollState()
    Column(
        Modifier.fillMaxSize().background(Obsidian).statusBarsPadding().navigationBarsPadding()
            .verticalScroll(scroll).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            AnimatedRedmiLogo(Modifier.width(120.dp))
            Spacer(Modifier.weight(1f))
            PillButton("DONE", accent = true) { Nav.screen = 0 }
        }
        WizardCard()
        SectionCard("Modules") {
            SettingSwitch("Swipe up to lock", "mod_swipelock", "Real screen lock through the accessibility service")
            SettingSwitch("Lock screen overlay", "mod_lockscreen", "Pull down on the left half of the home screen")
            SettingSwitch("Control Center", "mod_cc", "Pull down on the right half of the home screen")
            SettingSwitch("App Vault", "mod_vault", "Two-finger pinch-in, fingerprint locked")
            SettingSwitch("Dynamic Island", "mod_island")
            SettingSwitch("Game Space", "mod_gamespace", "Boot splash, sidebar, crosshair, shields for marked games")
            SettingSwitch("Double back-tap", "mod_backtap", "Accelerometer and gyroscope tap detector")
        }
        SectionCard("Layout presets") {
            IntChips("preset", listOf("Ultra-Minimal", "iOS Pro Grid", "REDMI Tactical"))
            RText("Hold an empty spot on the home screen to return here.", size = 11.sp, color = TextDim)
        }
        IconStudioCard()
        SectionCard("Dynamic Island") {
            SettingSlider("X offset", "isl_x", -220f..220f, "dp")
            SettingSlider("Y offset", "isl_y", 0f..80f, "dp")
            SettingSlider("Width", "isl_w", 60f..220f, "dp")
            SettingSlider("Height", "isl_h", 20f..60f, "dp")
            SettingSlider("Charge limit alert", "isl_limit", 50f..100f, "%")
        }
        SectionCard("Game Space") {
            RText("Mark games with a long-press on any app icon.", size = 11.sp, color = TextDim)
            SettingSwitch("Pre-Game Boost", "boost_on")
            SettingSwitch("Lock brightness", "boost_bright", "Needs Modify system settings")
            SettingSwitch("Do Not Disturb", "boost_dnd", "Needs Do Not Disturb access")
            SettingSlider("Locked brightness", "boost_level", 1f..255f)
            CrosshairStudio()
            DeadZoneControls()
            TriggerControls()
        }
        SectionCard("Double back-tap") {
            SettingSlider("Sensitivity threshold (uncalibrated)", "bt_sens", 1.5f..12f, " m/s2", 1)
            IntChips("bt_action", listOf("Screenshot", "Game Space"))
        }
        SectionCard("Lock screen shortcuts") {
            val opts = listOf("torch" to "Torch", "camera" to "Camera", "phone" to "Phone", "none" to "None")
            RText("Left", size = 12.sp, color = TextDim)
            StrChips("ls_left", opts)
            RText("Right", size = 12.sp, color = TextDim)
            StrChips("ls_right", opts)
        }
        FontCard()
        LabCard()
        Spacer(Modifier.height(24.dp))
    }
}

@Composable
private fun IconStudioCard() {
    val apps = Apps.visible().take(4)
    SectionCard("Custom icon studio") {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceEvenly) {
            apps.forEach { AppIcon(it) { } }
        }
        SettingSlider("Icon scale", "icon_scale", 0.7f..1.3f, "x", 2)
        SettingSlider("Corner radius", "icon_radius", 0f..0.5f, "", 2)
        RText("Tint", size = 12.sp, color = TextDim)
        IntChips("icon_tint", listOf("Original", "Dark", "Crimson Red", "Clear Glass"))
        SettingSwitch("Hide labels", "hide_labels")
        RText("Rename an app: long-press its icon.", size = 11.sp, color = TextDim)
    }
}

@Composable
private fun FontCard() {
    val ctx = LocalContext.current
    val picker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            if (Fonts.import(ctx, uri)) {
                Cfg.put("font_on", true)
                toast(ctx, "Font loaded")
            } else {
                toast(ctx, "Not a valid .ttf / .otf font")
            }
        }
    }
    SectionCard("Font manager") {
        RText(if (Fonts.loaded) "Custom font loaded" else "No custom font imported", size = 12.sp, color = TextDim)
        SettingSwitch("Use custom font", "font_on", "Applied to clocks and labels")
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            PillButton("IMPORT .TTF", accent = true) { picker.launch(arrayOf("*/*")) }
            PillButton("REMOVE") {
                Fonts.remove(ctx)
                Cfg.put("font_on", false)
            }
        }
    }
}

@Composable
private fun LabCard() {
    val ctx = LocalContext.current
    val export = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/json")) { uri ->
        if (uri != null) {
            try {
                ctx.contentResolver.openOutputStream(uri)?.use { it.write(Cfg.exportJson().toByteArray(Charsets.UTF_8)) }
                toast(ctx, "Backup saved")
            } catch (e: Exception) {
                toast(ctx, "Export failed")
            }
        }
    }
    val import = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            try {
                val text = ctx.contentResolver.openInputStream(uri)?.use { String(it.readBytes(), Charsets.UTF_8) } ?: ""
                toast(ctx, if (Cfg.importJson(text)) "Setup restored" else "Not a REDMI OS backup")
            } catch (e: Exception) {
                toast(ctx, "Import failed")
            }
        }
    }
    SectionCard("Performance and engine lab") {
        SettingSwitch("Live blur", "perf_blur", "Blurs the home layer while sheets are pulled down")
        SettingSwitch("3D gyro parallax", "perf_parallax", "Home glow and lock screen clock depth")
        SettingSwitch("Edge lighting", "perf_edge", "Crimson edge pulse on new notifications")
        SettingSwitch("Taptic feedback", "perf_taptic")
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            PillButton("EXPORT .JSON", accent = true) { export.launch("redmi-os-backup.json") }
            PillButton("IMPORT .JSON") { import.launch(arrayOf("application/json", "text/plain", "*/*")) }
        }
    }
}
