#!/usr/bin/env python3
# build_redmi_os.py - generates the REDMI Turbo OS Android project (Kotlin + Jetpack Compose).
# Usage:  python build_redmi_os.py [target_dir]     (default: current directory)
import os
import sys

FILES = {}
PKG = "com.redmi.turbo.os"
SRC = "app/src/main/java/com/redmi/turbo/os/"

UI_IMPORTS = '''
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

'''


def add(path, text):
    FILES[path] = text.lstrip("\n")


def kt(name, body, extra_imports=""):
    add(SRC + name, "@file:OptIn(androidx.compose.foundation.ExperimentalFoundationApi::class)\npackage " + PKG + "\n" + UI_IMPORTS + extra_imports + "\n" + body)


# ----------------------------------------------------------------------------------------
# Gradle / CI
# ----------------------------------------------------------------------------------------
add("settings.gradle.kts", r'''
pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}
rootProject.name = "REDMI-Turbo-OS"
include(":app")
''')

add("build.gradle.kts", r'''
plugins {
    alias(libs.plugins.android.application) apply false
    alias(libs.plugins.kotlin.android) apply false
    alias(libs.plugins.kotlin.compose) apply false
}
''')

add("gradle.properties", r'''
org.gradle.jvmargs=-Xmx3g -Dfile.encoding=UTF-8
org.gradle.caching=true
android.useAndroidX=true
android.nonTransitiveRClass=true
kotlin.code.style=official
''')

add("gradle/libs.versions.toml", r'''
[versions]
agp = "8.7.2"
kotlin = "2.0.21"
composeBom = "2024.10.01"
coreKtx = "1.13.1"
activityCompose = "1.9.3"
lifecycle = "2.8.7"
biometric = "1.1.0"
fragment = "1.8.5"

[libraries]
androidx-core-ktx = { group = "androidx.core", name = "core-ktx", version.ref = "coreKtx" }
androidx-activity-compose = { group = "androidx.activity", name = "activity-compose", version.ref = "activityCompose" }
androidx-lifecycle-runtime-ktx = { group = "androidx.lifecycle", name = "lifecycle-runtime-ktx", version.ref = "lifecycle" }
androidx-lifecycle-viewmodel-ktx = { group = "androidx.lifecycle", name = "lifecycle-viewmodel-ktx", version.ref = "lifecycle" }
androidx-biometric = { group = "androidx.biometric", name = "biometric", version.ref = "biometric" }
androidx-fragment-ktx = { group = "androidx.fragment", name = "fragment-ktx", version.ref = "fragment" }
androidx-compose-bom = { group = "androidx.compose", name = "compose-bom", version.ref = "composeBom" }
androidx-compose-ui = { group = "androidx.compose.ui", name = "ui" }
androidx-compose-foundation = { group = "androidx.compose.foundation", name = "foundation" }
androidx-compose-material3 = { group = "androidx.compose.material3", name = "material3" }

[plugins]
android-application = { id = "com.android.application", version.ref = "agp" }
kotlin-android = { id = "org.jetbrains.kotlin.android", version.ref = "kotlin" }
kotlin-compose = { id = "org.jetbrains.kotlin.plugin.compose", version.ref = "kotlin" }
''')

add("app/build.gradle.kts", r'''
plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.android)
    alias(libs.plugins.kotlin.compose)
}

android {
    namespace = "com.redmi.turbo.os"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.redmi.turbo.os"
        minSdk = 31
        targetSdk = 35
        versionCode = 1
        versionName = "1.0"
    }

    buildTypes {
        release {
            isMinifyEnabled = false
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions {
        jvmTarget = "17"
    }
    buildFeatures {
        compose = true
    }
    packaging {
        resources {
            excludes += "/META-INF/{AL2.0,LGPL2.1}"
        }
    }
}

dependencies {
    implementation(platform(libs.androidx.compose.bom))
    implementation(libs.androidx.compose.ui)
    implementation(libs.androidx.compose.foundation)
    implementation(libs.androidx.compose.material3)
    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.activity.compose)
    implementation(libs.androidx.lifecycle.runtime.ktx)
    implementation(libs.androidx.lifecycle.viewmodel.ktx)
    implementation(libs.androidx.fragment.ktx)
    implementation(libs.androidx.biometric)
}
''')

add(".github/workflows/build.yml", r'''
name: Build REDMI Turbo OS

on:
  push:
  pull_request:
  workflow_dispatch:

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Set up Java 17
        uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: "17"

      - name: Set up Gradle
        uses: gradle/actions/setup-gradle@v4
        with:
          gradle-version: "8.10.2"

      - name: Generate Gradle wrapper
        run: gradle wrapper --gradle-version 8.10.2

      - name: Make wrapper executable
        run: chmod +x ./gradlew

      - name: Assemble debug APK
        run: ./gradlew assembleDebug --stacktrace

      - name: Upload APK
        uses: actions/upload-artifact@v4
        with:
          name: REDMI-Turbo-OS-APK
          path: app/build/outputs/apk/debug/app-debug.apk
          if-no-files-found: error
''')

# ----------------------------------------------------------------------------------------
# Manifest + resources
# ----------------------------------------------------------------------------------------
add("app/src/main/AndroidManifest.xml", r'''
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:tools="http://schemas.android.com/tools">

    <uses-permission android:name="android.permission.SYSTEM_ALERT_WINDOW" />
    <uses-permission
        android:name="android.permission.BIND_ACCESSIBILITY_SERVICE"
        tools:ignore="ProtectedPermissions" />
    <uses-permission
        android:name="android.permission.BIND_NOTIFICATION_LISTENER_SERVICE"
        tools:ignore="ProtectedPermissions" />
    <uses-permission
        android:name="android.permission.PACKAGE_USAGE_STATS"
        tools:ignore="ProtectedPermissions" />
    <uses-permission android:name="android.permission.USE_BIOMETRIC" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_SPECIAL_USE" />
    <uses-permission android:name="android.permission.VIBRATE" />
    <uses-permission android:name="android.permission.REQUEST_IGNORE_BATTERY_OPTIMIZATIONS" />
    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />
    <uses-permission
        android:name="android.permission.WRITE_SETTINGS"
        tools:ignore="ProtectedPermissions" />
    <uses-permission android:name="android.permission.ACCESS_NOTIFICATION_POLICY" />
    <uses-permission android:name="android.permission.KILL_BACKGROUND_PROCESSES" />
    <uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />

    <queries>
        <intent>
            <action android:name="android.intent.action.MAIN" />
            <category android:name="android.intent.category.LAUNCHER" />
        </intent>
        <intent>
            <action android:name="android.intent.action.DIAL" />
        </intent>
        <intent>
            <action android:name="android.intent.action.VIEW" />
            <data android:scheme="sms" />
        </intent>
        <intent>
            <action android:name="android.intent.action.VIEW" />
            <data android:scheme="https" />
        </intent>
        <intent>
            <action android:name="android.media.action.STILL_IMAGE_CAMERA" />
        </intent>
    </queries>

    <application
        android:allowBackup="false"
        android:icon="@drawable/ic_launcher"
        android:label="@string/app_name"
        android:supportsRtl="true"
        android:theme="@style/Theme.RedmiOS">

        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:launchMode="singleTask"
            android:resumeWhilePausing="true"
            android:screenOrientation="unspecified"
            android:stateNotNeeded="true"
            android:windowSoftInputMode="adjustPan">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.HOME" />
                <category android:name="android.intent.category.DEFAULT" />
            </intent-filter>
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>

        <service
            android:name=".RedmiAccessibilityService"
            android:exported="true"
            android:label="@string/app_name"
            android:permission="android.permission.BIND_ACCESSIBILITY_SERVICE">
            <intent-filter>
                <action android:name="android.accessibilityservice.AccessibilityService" />
            </intent-filter>
            <meta-data
                android:name="android.accessibilityservice"
                android:resource="@xml/accessibility_service_config" />
        </service>

        <service
            android:name=".RedmiNotificationListener"
            android:exported="true"
            android:label="@string/app_name"
            android:permission="android.permission.BIND_NOTIFICATION_LISTENER_SERVICE">
            <intent-filter>
                <action android:name="android.service.notification.NotificationListenerService" />
            </intent-filter>
        </service>

        <service
            android:name=".OverlayService"
            android:exported="false"
            android:foregroundServiceType="specialUse">
            <property
                android:name="android.app.PROPERTY_SPECIAL_USE_FGS_SUBTYPE"
                android:value="launcher_overlay_island_and_game_panel" />
        </service>
        <receiver
            android:name=".RedmiAdminReceiver"
            android:exported="true"
            android:permission="android.permission.BIND_DEVICE_ADMIN">
            <meta-data
                android:name="android.app.device_admin"
                android:resource="@xml/device_admin" />
            <intent-filter>
                <action android:name="android.app.action.DEVICE_ADMIN_ENABLED" />
            </intent-filter>
        </receiver>
    </application>
</manifest>
''')

add("app/src/main/res/values/strings.xml", r'''
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="app_name">REDMI OS</string>
    <string name="a11y_description">Lets REDMI OS lock the screen, take screenshots, detect the foreground game and tap mapped trigger points.</string>
</resources>
''')

add("app/src/main/res/values/themes.xml", r'''
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="Theme.RedmiOS" parent="android:Theme.Material.NoActionBar">
        <item name="android:windowBackground">@android:color/black</item>
        <item name="android:statusBarColor">@android:color/transparent</item>
        <item name="android:navigationBarColor">@android:color/transparent</item>
        <item name="android:windowShowWallpaper">false</item>
        <item name="android:windowLayoutInDisplayCutoutMode">shortEdges</item>
    </style>
</resources>
''')

add("app/src/main/res/xml/accessibility_service_config.xml", r'''
<?xml version="1.0" encoding="utf-8"?>
<accessibility-service xmlns:android="http://schemas.android.com/apk/res/android"
    android:accessibilityEventTypes="typeWindowStateChanged"
    android:accessibilityFeedbackType="feedbackGeneric"
    android:accessibilityFlags="flagDefault"
    android:canPerformGestures="true"
    android:canRetrieveWindowContent="false"
    android:description="@string/a11y_description"
    android:notificationTimeout="100" />
''')

add("app/src/main/res/drawable/ic_launcher.xml", r'''
<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="96dp"
    android:height="96dp"
    android:viewportWidth="96"
    android:viewportHeight="96">
    <path
        android:fillColor="#050505"
        android:pathData="M0,0h96v96h-96z" />
    <path
        android:fillColor="#E60026"
        android:pathData="M24,22h10v52h-10z" />
    <path
        android:fillColor="#E60026"
        android:pathData="M34,22h26l14,14v12l-12,12h-28v-10h24l4,-4v-4l-4,-4h-24z" />
    <path
        android:fillColor="#E60026"
        android:pathData="M48,58h12l14,16h-13z" />
</vector>
''')

add("app/src/main/res/xml/device_admin.xml", r'''
<?xml version="1.0" encoding="utf-8"?>
<device-admin xmlns:android="http://android.com">
    <uses-policies>
        <force-lock />
    </uses-policies>
</device-admin>
''')

# ----------------------------------------------------------------------------------------
# Cfg.kt : config store, fonts, clipboard history
# ----------------------------------------------------------------------------------------
add(SRC + "Cfg.kt", r'''
package com.redmi.turbo.os
import androidx.core.graphics.drawable.toBitmap

import android.content.Context
import android.content.SharedPreferences
import android.graphics.Typeface
import android.net.Uri
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.text.font.FontFamily
import org.json.JSONObject
import java.io.File

/** Single key/value config. Reads are snapshot-state reads, so Compose recomposes on change. */
object Cfg {
    private var sp: SharedPreferences? = null
    private val map = mutableStateMapOf<String, String>()

    private val defaults: Map<String, String> = mapOf(
        "preset" to "1",
        "mode" to "chill",
        "mod_swipelock" to "true",
        "mod_lockscreen" to "true",
        "mod_cc" to "true",
        "mod_vault" to "true",
        "mod_island" to "true",
        "mod_gamespace" to "true",
        "mod_backtap" to "false",
        "perf_blur" to "true",
        "perf_parallax" to "true",
        "perf_edge" to "true",
        "perf_taptic" to "true",
        "icon_scale" to "1.0",
        "icon_radius" to "0.28",
        "icon_tint" to "0",
        "hide_labels" to "false",
        "dock" to "",
        "isl_x" to "0",
        "isl_y" to "8",
        "isl_w" to "96",
        "isl_h" to "30",
        "isl_limit" to "80",
        "ch_on" to "false",
        "ch_shape" to "0",
        "ch_color" to "0",
        "ch_size" to "28",
        "ch_x" to "0",
        "ch_y" to "0",
        "dz_on" to "true",
        "dz_w" to "22",
        "trig_on" to "false",
        "trig_l_x" to "0.12",
        "trig_l_y" to "0.50",
        "trig_r_x" to "0.88",
        "trig_r_y" to "0.50",
        "boost_on" to "true",
        "boost_bright" to "true",
        "boost_dnd" to "true",
        "boost_level" to "255",
        "bt_sens" to "4.5",
        "bt_action" to "0",
        "ls_left" to "torch",
        "ls_right" to "camera",
        "warmth" to "0",
        "font_on" to "false"
    )

    @Synchronized
    fun init(ctx: Context) {
        if (sp != null) return
        val p = ctx.applicationContext.getSharedPreferences("redmi_os", Context.MODE_PRIVATE)
        sp = p
        for ((k, v) in p.all) {
            if (v is String) map[k] = v
        }
    }

    fun s(key: String): String = map[key] ?: defaults[key] ?: ""
    fun b(key: String): Boolean = s(key) == "true"
    fun i(key: String): Int = s(key).toFloatOrNull()?.toInt() ?: 0
    fun f(key: String): Float = s(key).toFloatOrNull() ?: 0f

    fun put(key: String, value: Any) {
        val v = value.toString()
        map[key] = v
        sp?.edit()?.putString(key, v)?.apply()
    }

    fun applyMode(beast: Boolean) {
        put("mode", if (beast) "beast" else "chill")
        put("preset", if (beast) 2 else 1)
        put("perf_blur", !beast)
        put("perf_parallax", !beast)
        put("perf_edge", beast)
        if (beast) {
            put("mod_gamespace", true)
            put("mod_island", true)
        }
    }

    fun exportJson(): String {
        val o = JSONObject()
        o.put("_format", "redmi-os-backup-1")
        for ((k, v) in defaults) o.put(k, map[k] ?: v)
        for ((k, v) in map) o.put(k, v)
        return o.toString(2)
    }

    fun importJson(text: String): Boolean {
        return try {
            val o = JSONObject(text)
            if (o.optString("_format") != "redmi-os-backup-1") return false
            val it = o.keys()
            while (it.hasNext()) {
                val k = it.next()
                if (k.startsWith("_")) continue
                put(k, o.get(k).toString())
            }
            true
        } catch (e: Exception) {
            false
        }
    }
}

/** User-imported .ttf applied to clocks and labels. */
object Fonts {
    var family by mutableStateOf<FontFamily>(FontFamily.Default)
    var loaded by mutableStateOf(false)

    private fun file(ctx: Context) = File(ctx.filesDir, "custom_font.ttf")

    fun current(): FontFamily = if (Cfg.b("font_on") && loaded) family else FontFamily.Default

    fun load(ctx: Context): Boolean {
        return try {
            val f = file(ctx)
            if (!f.exists()) {
                loaded = false
                false
            } else {
                family = FontFamily(Typeface.createFromFile(f))
                loaded = true
                true
            }
        } catch (e: Exception) {
            loaded = false
            false
        }
    }

    fun import(ctx: Context, uri: Uri): Boolean {
        return try {
            val f = file(ctx)
            ctx.contentResolver.openInputStream(uri)?.use { ins ->
                f.outputStream().use { out -> ins.copyTo(out) }
            } ?: return false
            val head = ByteArray(4)
            f.inputStream().use { it.read(head) }
            val sig = String(head, Charsets.ISO_8859_1)
            val ok = (head[0].toInt() == 0 && head[1].toInt() == 1 && head[2].toInt() == 0 && head[3].toInt() == 0) ||
                sig == "true" || sig == "OTTO" || sig == "ttcf"
            if (!ok) {
                f.delete()
                return false
            }
            load(ctx)
        } catch (e: Exception) {
            false
        }
    }

    fun remove(ctx: Context) {
        file(ctx).delete()
        loaded = false
        family = FontFamily.Default
    }
}

object ClipHistory {
    val items = mutableStateListOf<String>()
    fun add(s: String?) {
        if (s.isNullOrBlank()) return
        items.remove(s)
        items.add(0, s)
        while (items.size > 10) items.removeAt(items.lastIndex)
    }
}
''')

# ----------------------------------------------------------------------------------------
# Ui.kt : theme + shared components
# ----------------------------------------------------------------------------------------
kt("Ui.kt", r'''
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
''')

# ----------------------------------------------------------------------------------------
# Logo.kt : native vector wordmark, spotlight beam, turbine, boot splash
# ----------------------------------------------------------------------------------------
kt("Logo.kt", r'''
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
''')

# ----------------------------------------------------------------------------------------
# Telemetry.kt : live stats, motion hub, notification/media holders
# ----------------------------------------------------------------------------------------
kt("Telemetry.kt", r'''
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
''', "import android.content.ComponentName\n")

# ----------------------------------------------------------------------------------------
# Services.kt : accessibility, notification listener, overlay service
# ----------------------------------------------------------------------------------------
add(SRC + "Services.kt", r'''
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
''')

# ----------------------------------------------------------------------------------------
# Overlay.kt : game state, island, game sidebar, crosshair, dead zones, triggers, warmth
# ----------------------------------------------------------------------------------------
kt("Overlay.kt", r'''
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
''')

# ----------------------------------------------------------------------------------------
# Apps.kt : app list, icon cache, AppIcon, launch helpers
# ----------------------------------------------------------------------------------------
kt("Apps.kt", r'''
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
                val bmp = d.toBitmap(144, 144).asImageBitmap()
                cache[pkg] = bmp
                bmp
            } catch (e: Exception) {
                null
            }
        }
    }
}


private fun android.graphics.drawable.Drawable.toBitmap(w: Int, h: Int): android.graphics.Bitmap {
    if (this is android.graphics.drawable.BitmapDrawable && bitmap != null) {
        return android.graphics.Bitmap.createScaledBitmap(bitmap, w, h, true)
    }
    val bmp = android.graphics.Bitmap.createBitmap(w, h, android.graphics.Bitmap.Config.ARGB_8888)
    val canvas = android.graphics.Canvas(bmp)
    setBounds(0, 0, w, h)
    draw(canvas)
    return bmp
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
''', "import androidx.compose.ui.draw.clip\n")

# ----------------------------------------------------------------------------------------
# Home.kt : root, gestures, presets, lock screen, control center, vault, folder, morph
# ----------------------------------------------------------------------------------------
kt("Home.kt", r'''
typealias Prog = Animatable<Float, AnimationVector1D>

class HomeActions(val open: (AppEntry, Rect?) -> Unit, val menu: (AppEntry) -> Unit)

sealed class Cell {
    object Settings : Cell()
    class Folder(val apps: List<AppEntry>) : Cell()
    class App(val app: AppEntry) : Cell()
}

@Composable
fun RedmiOsRoot() {
    val ctx = LocalContext.current
    var booted by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()

    LaunchedEffect(Nav.resume) {
        if (Nav.morph != null) {
            Nav.morphP.animateTo(0f, iosSpring())
            Nav.morph = null
        }
        OverlayService.sync(ctx)
    }
    LaunchedEffect(Unit) {
        snapshotFlow { listOf(Cfg.b("mod_island"), Cfg.b("mod_backtap"), Cfg.f("warmth") > 0f) }
            .collect { OverlayService.sync(ctx) }
    }

    BackHandler(enabled = Nav.screen != 0 || Nav.vaultOpen || Nav.menuApp != null || Nav.folderOpen || Nav.showGames) {
        when {
            Nav.menuApp != null -> Nav.menuApp = null
            Nav.vaultOpen -> Nav.vaultOpen = false
            Nav.folderOpen -> Nav.folderOpen = false
            Nav.showGames -> Nav.showGames = false
            else -> Nav.screen = 0
        }
    }

    BoxWithConstraints(Modifier.fillMaxSize().background(Obsidian)) {
        val wPx = with(LocalDensity.current) { maxWidth.toPx() }
        val hPx = with(LocalDensity.current) { maxHeight.toPx() }
        val view = LocalView.current
        val actions = remember {
            HomeActions(
                open = { app, rect -> Launch.app(ctx, scope, view, app, rect) },
                menu = { Nav.menuApp = it }
            )
        }
        if (Nav.screen == 0) HomeScreen(actions) else SettingsScreen()

        val apps = Apps.visible()
        FolderLayer(actions, apps.filter { Cfg.b("game:" + it.pkg) })
        VaultLayer(actions)
        GamePickerLayer(actions, apps.filter { Cfg.b("game:" + it.pkg) })
        Nav.menuApp?.let { IconMenu(it, apps) }

        val m = Nav.morph
        if (m != null) {
            val p = Nav.morphP.value
            val r = lerp(m.rect, Rect(0f, 0f, wPx, hPx), p)
            val d = LocalDensity.current
            Box(
                Modifier
                    .offset { IntOffset(r.left.roundToInt(), r.top.roundToInt()) }
                    .size(with(d) { r.width.coerceAtLeast(1f).toDp() }, with(d) { r.height.coerceAtLeast(1f).toDp() })
                    .clip(RoundedCornerShape(lerp(18f, 0f, p.coerceIn(0f, 1f)).dp))
                    .background(Obsidian)
                    .border(0.5.dp, Crimson.copy(alpha = 1f - p.coerceIn(0f, 1f)), RoundedCornerShape(lerp(18f, 0f, p.coerceIn(0f, 1f)).dp)),
                contentAlignment = Alignment.Center
            ) { RText(m.label, size = 16.sp, color = Color.White.copy(alpha = p.coerceIn(0f, 1f))) }
        }

        EdgeLighting()

        Nav.gameBoot?.let { gp ->
            RedmiBoot(true) {
                Nav.gameBoot = null
                OverlayService.enterGame(ctx, gp)
                Launch.pkg(ctx, gp)
            }
        }
        if (!booted) RedmiBoot(false) { booted = true }
    }
}

@Composable
private fun EdgeLighting() {
    if (!Cfg.b("perf_edge")) return
    val a = remember { Animatable(0f) }
    val stamp = NotifHolder.items.firstOrNull()?.time ?: 0L
    val first = remember { stamp }
    LaunchedEffect(stamp) {
        if (stamp != 0L && stamp != first) {
            repeat(2) {
                a.animateTo(1f, tween(350))
                a.animateTo(0f, tween(450))
            }
        }
    }
    Canvas(Modifier.fillMaxSize()) {
        if (a.value > 0.01f) {
            val r = CornerRadius(44.dp.toPx())
            drawRoundRect(Crimson.copy(alpha = 0.25f * a.value), cornerRadius = r, style = Stroke(14.dp.toPx()))
            drawRoundRect(Crimson.copy(alpha = a.value), cornerRadius = r, style = Stroke(3.dp.toPx()))
        }
    }
}

private fun Modifier.homeGestures(
    active: () -> Boolean,
    blocked: () -> Rect,
    onPull: (Boolean, Float) -> Unit,
    onPullEnd: (Boolean) -> Unit,
    onSwipeUp: () -> Unit,
    onPinch: () -> Unit
): Modifier = pointerInput(Unit) {
    awaitEachGesture {
        val first = awaitFirstDown(requireUnconsumed = false, pass = PointerEventPass.Initial)
        val w = size.width.toFloat()
        val h = size.height.toFloat()
        val slop = viewConfiguration.touchSlop
        val sx = first.position.x
        val sy = first.position.y
        val left = sx < w / 2f
        var mode = 0
        var pinchStart = -1f
        val ok = active() && !blocked().contains(first.position)
        do {
            val ev = awaitPointerEvent(PointerEventPass.Initial)
            if (ok) {
                val pressed = ev.changes.filter { it.pressed }
                if (pressed.size >= 2) {
                    val d = (pressed[0].position - pressed[1].position).getDistance()
                    if (pinchStart < 0f) {
                        pinchStart = d
                    } else if (mode != 3 && d < pinchStart * 0.65f) {
                        if (mode == 1) onPullEnd(left)
                        mode = 3
                        onPinch()
                    }
                } else if (pressed.size == 1 && pinchStart < 0f) {
                    val dy = pressed[0].position.y - sy
                    val dx = pressed[0].position.x - sx
                    if (mode == 0 && abs(dy) > slop * 2f && abs(dy) > abs(dx) * 1.8f) {
                        mode = if (dy > 0f && sy < h * 0.45f) 1 else if (dy < 0f && sy > h * 0.55f) 2 else 4
                    }
                    if (mode == 1) onPull(left, dy.coerceAtLeast(0f))
                    if (mode == 2 && dy < -h * 0.12f) {
                        mode = 4
                        onSwipeUp()
                    }
                }
            }
        } while (ev.changes.any { it.pressed })
        if (mode == 1) onPullEnd(left)
    }
}

@OptIn(ExperimentalFoundationApi::class)
@Composable
fun HomeScreen(actions: HomeActions) {
    val ctx = LocalContext.current
    val view = LocalView.current
    val scope = rememberCoroutineScope()
    val apps = Apps.visible()
    val lockP = remember { Animatable(0f) }
    val ccP = remember { Animatable(0f) }
    val block = remember { mutableStateOf(Rect.Zero) }
    val parallaxOn = Cfg.b("perf_parallax")
    DisposableEffect(parallaxOn) {
        if (parallaxOn) MotionHub.acquire(ctx)
        onDispose { if (parallaxOn) MotionHub.release() }
    }

    BoxWithConstraints(Modifier.fillMaxSize()) {
        val hPx = with(LocalDensity.current) { maxHeight.toPx() }
        val overlayP = max(lockP.value, ccP.value)
        val blurDp = if (Cfg.b("perf_blur")) (overlayP * 20f).dp else 0.dp
        Box(
            Modifier
                .fillMaxSize()
                .homeGestures(
                    active = { lockP.value < 0.01f && ccP.value < 0.01f },
                    blocked = { block.value },
                    onPull = { left, dy ->
                        scope.launch {
                            if (left && Cfg.b("mod_lockscreen")) lockP.snapTo((dy / hPx).coerceIn(0f, 1f))
                            else if (!left && Cfg.b("mod_cc")) ccP.snapTo((dy / hPx).coerceIn(0f, 1f))
                        }
                    },
                    onPullEnd = { left ->
                        scope.launch {
                            val a = if (left) lockP else ccP
                            val open = a.value > 0.3f
                            a.animateTo(if (open) 1f else 0f, iosSpring())
                            if (open) view.tap(HapticFeedbackConstants.CONFIRM)
                        }
                    },
                    onSwipeUp = {
                        if (Cfg.b("mod_swipelock")) {
                            view.tap(HapticFeedbackConstants.CONFIRM)
                            if (!RedmiAccessibilityService.lockScreen(ctx)) {
                                toast(ctx, "Enable the REDMI accessibility service (Settings > Wizard)")
                            }
                        }
                    },
                    onPinch = {
                        if (Cfg.b("mod_vault")) {
                            val act = ctx as? FragmentActivity
                            if (act != null) Vault.prompt(act) { Nav.vaultOpen = true }
                        }
                    }
                )
        ) {
            Box(
                Modifier
                    .fillMaxSize()
                    .then(if (blurDp > 0.5.dp) Modifier.blur(blurDp) else Modifier)
                    .combinedClickable(
                        interactionSource = remember { MutableInteractionSource() }, indication = null,
                        onClick = {}, onLongClick = { Nav.screen = 1 }
                    )
            ) {
                Canvas(Modifier.fillMaxSize()) {
                    val tx = if (parallaxOn) MotionHub.tiltX else 0f
                    drawRect(
                        Brush.radialGradient(
                            listOf(Crimson.copy(alpha = 0.16f), Color.Transparent),
                            center = Offset(size.width * (0.82f - tx * 0.12f), size.height * 0.10f),
                            radius = size.width * 0.9f
                        )
                    )
                }
                when (Cfg.i("preset")) {
                    0 -> MinimalHome(actions, apps)
                    2 -> TacticalHome(actions, apps)
                    else -> ProHome(actions, apps, block)
                }
            }
            LockScreenLayer(lockP, hPx)
            ControlCenterLayer(ccP, hPx)
        }
    }
}

@Composable
fun nowMillis(): Long {
    val s by produceState(System.currentTimeMillis()) {
        while (true) {
            value = System.currentTimeMillis()
            delay(1000)
        }
    }
    return s
}

@Composable
fun BigClock(size: TextUnit, modifier: Modifier = Modifier) {
    val ctx = LocalContext.current
    val t = nowMillis()
    val pat = if (android.text.format.DateFormat.is24HourFormat(ctx)) "HH:mm" else "h:mm"
    val time = java.text.SimpleDateFormat(pat, Locale.getDefault()).format(java.util.Date(t))
    val date = java.text.SimpleDateFormat("EEEE, d MMMM", Locale.getDefault()).format(java.util.Date(t))
    Column(modifier, horizontalAlignment = Alignment.CenterHorizontally) {
        RText(date.uppercase(), size = 12.sp, color = Crimson, weight = FontWeight.SemiBold, spacing = 3.sp)
        RText(time, size = size, weight = FontWeight.Light)
    }
}

@Composable
private fun HomeDock(a: HomeActions, apps: List<AppEntry>) {
    val ctx = LocalContext.current
    val pk = remember(apps, Cfg.s("dock")) { dockPackages(ctx, apps) }
    Row(
        Modifier
            .fillMaxWidth()
            .padding(horizontal = 12.dp, vertical = 8.dp)
            .glass(RoundedCornerShape(30.dp))
            .padding(12.dp),
        horizontalArrangement = Arrangement.SpaceEvenly
    ) {
        pk.mapNotNull { p -> apps.firstOrNull { it.pkg == p } }.forEach { app ->
            AppIcon(app, size = 56.dp, showLabel = false, onLongClick = { a.menu(app) }) { r -> a.open(app, r) }
        }
    }
    Box(
        Modifier
            .padding(bottom = 6.dp)
            .width(134.dp)
            .height(5.dp)
            .clip(RoundedCornerShape(50))
            .background(Color.White.copy(alpha = 0.7f))
    )
}

@Composable
private fun MinimalHome(a: HomeActions, apps: List<AppEntry>) {
    Column(
        Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding().padding(16.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Spacer(Modifier.weight(1f))
        BigClock(88.sp)
        Spacer(Modifier.weight(1.3f))
        HomeDock(a, apps)
    }
}

@Composable
private fun ProHome(a: HomeActions, apps: List<AppEntry>, block: MutableState<Rect>) {
    val ctx = LocalContext.current
    DisposableEffect(Unit) {
        Telemetry.acquire(ctx, false)
        onDispose { Telemetry.release(false) }
    }
    val games = apps.filter { Cfg.b("game:" + it.pkg) }
    val dockSet = remember(apps, Cfg.s("dock")) { dockPackages(ctx, apps).toSet() }
    val cells = buildList<Cell> {
        add(Cell.Settings)
        if (games.isNotEmpty()) add(Cell.Folder(games))
        apps.filter { it.pkg !in dockSet && !Cfg.b("game:" + it.pkg) }.forEach { add(Cell.App(it)) }
    }
    val pages = listOf(cells.take(8)) + cells.drop(8).chunked(20)
    val ps = rememberPagerState(pageCount = { pages.size + 1 })

    Column(Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
        HorizontalPager(
            state = ps, modifier = Modifier.weight(1f),
            flingBehavior = PagerDefaults.flingBehavior(state = ps, snapAnimationSpec = iosSpring())
        ) { page ->
            if (page < pages.size) {
                Column(
                    Modifier.fillMaxSize().padding(horizontal = 16.dp, vertical = 12.dp),
                    verticalArrangement = Arrangement.spacedBy(16.dp)
                ) {
                    if (page == 0) {
                        SmartStack(
                            Modifier.fillMaxWidth().height(150.dp)
                                .onGloballyPositioned { block.value = it.boundsInRoot() }
                        )
                    }
                    GridPage(pages[page], a)
                }
            } else {
                AppLibrary(apps, a)
            }
        }
        Row(Modifier.fillMaxWidth().padding(vertical = 6.dp), horizontalArrangement = Arrangement.Center) {
            repeat(ps.pageCount) { i ->
                Box(
                    Modifier.padding(horizontal = 3.dp).size(6.dp).clip(CircleShape)
                        .background(if (i == ps.currentPage) Crimson else Hairline)
                )
            }
        }
        HomeDock(a, apps)
    }
}

@Composable
private fun GridPage(cells: List<Cell>, a: HomeActions) {
    Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
        cells.chunked(4).forEach { row ->
            Row(Modifier.fillMaxWidth()) {
                row.forEach { c -> Box(Modifier.weight(1f), contentAlignment = Alignment.Center) { CellView(c, a) } }
                repeat(4 - row.size) { Spacer(Modifier.weight(1f)) }
            }
        }
    }
}

@Composable
private fun CellView(c: Cell, a: HomeActions) {
    val box = (60f * Cfg.f("icon_scale")).dp
    when (c) {
        is Cell.Settings -> Column(
            Modifier.clickable { Nav.screen = 1 },
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Box(Modifier.size(box).glass(RoundedCornerShape(18.dp), accent = true), contentAlignment = Alignment.Center) {
                RedmiLogo(0.5f, Modifier.width(44.dp))
            }
            if (!Cfg.b("hide_labels")) {
                Spacer(Modifier.height(5.dp))
                RText("REDMI OS", size = 11.sp, maxLines = 1)
            }
        }
        is Cell.Folder -> Column(
            Modifier.clickable { Nav.folderOpen = true },
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Box(Modifier.size(box).glass(RoundedCornerShape(18.dp)).padding(6.dp)) {
                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    c.apps.take(4).chunked(2).forEach { r ->
                        Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                            r.forEach { app -> AppIcon(app, size = 20.dp, showLabel = false) { } }
                        }
                    }
                }
            }
            if (!Cfg.b("hide_labels")) {
                Spacer(Modifier.height(5.dp))
                RText("Games", size = 11.sp, maxLines = 1)
            }
        }
        is Cell.App -> AppIcon(c.app, onLongClick = { a.menu(c.app) }) { r -> a.open(c.app, r) }
    }
}

@Composable
private fun SmartStack(modifier: Modifier) {
    val st = rememberPagerState(pageCount = { 4 })
    VerticalPager(
        state = st, modifier = modifier, pageSpacing = 10.dp,
        flingBehavior = PagerDefaults.flingBehavior(state = st, snapAnimationSpec = iosSpring())
    ) { page ->
        val off = (st.currentPage - page) + st.currentPageOffsetFraction
        Box(
            Modifier
                .fillMaxSize()
                .graphicsLayer {
                    cameraDistance = 14f * density
                    rotationX = (off * -55f).coerceIn(-90f, 90f)
                    alpha = (1f - abs(off) * 0.55f).coerceIn(0f, 1f)
                    val s = 1f - abs(off).coerceAtMost(1f) * 0.08f
                    scaleX = s
                    scaleY = s
                }
                .glass(RoundedCornerShape(24.dp), accent = page == 0)
                .padding(16.dp),
            contentAlignment = Alignment.CenterStart
        ) {
            when (page) {
                0 -> BigClock(46.sp, Modifier.fillMaxWidth())
                1 -> Column {
                    RText("BATTERY", size = 11.sp, color = Crimson, spacing = 2.sp)
                    RText(Telemetry.batteryPct.toString() + "%", size = 40.sp, weight = FontWeight.Light)
                    RText(
                        if (Telemetry.charging) "Charging - about " + f1(Telemetry.watts) + " W (est.)" else "On battery",
                        size = 12.sp, color = TextDim
                    )
                }
                2 -> Column {
                    RText("DEVICE", size = 11.sp, color = Crimson, spacing = 2.sp)
                    RText(f1(Telemetry.tempC) + " C", size = 36.sp, weight = FontWeight.Light)
                    RText("RAM " + Telemetry.ramPct + "% in use", size = 12.sp, color = TextDim)
                }
                else -> Column {
                    RText("NOTIFICATIONS", size = 11.sp, color = Crimson, spacing = 2.sp)
                    val n = NotifHolder.items
                    RText(n.size.toString(), size = 36.sp, weight = FontWeight.Light)
                    RText(
                        if (!Perms.notifListener(LocalContext.current)) "Enable notification access in Wizard"
                        else n.firstOrNull()?.title ?: "All clear",
                        size = 12.sp, color = TextDim, maxLines = 1
                    )
                }
            }
        }
    }
}

@Composable
private fun AppLibrary(apps: List<AppEntry>, a: HomeActions) {
    var q by remember { mutableStateOf("") }
    val groups = remember(apps) { apps.groupBy { categoryName(it.category) }.toList().sortedBy { it.first } }
    val filtered = if (q.isBlank()) null else apps.filter { Apps.name(it).contains(q, true) }
    LazyColumn(
        Modifier.fillMaxSize().padding(horizontal = 16.dp, vertical = 12.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        item {
            OutlinedTextField(
                value = q, onValueChange = { q = it }, singleLine = true,
                placeholder = { Text("App Library") },
                modifier = Modifier.fillMaxWidth(), shape = RoundedCornerShape(16.dp),
                colors = OutlinedTextFieldDefaults.colors(
                    focusedBorderColor = Crimson, unfocusedBorderColor = Hairline, cursorColor = Crimson,
                    focusedTextColor = Color.White, unfocusedTextColor = Color.White
                )
            )
        }
        if (filtered != null) {
            items(filtered.chunked(4)) { row ->
                Row(Modifier.fillMaxWidth()) {
                    row.forEach { app ->
                        AppIcon(app, Modifier.weight(1f), onLongClick = { a.menu(app) }) { r -> a.open(app, r) }
                    }
                    repeat(4 - row.size) { Spacer(Modifier.weight(1f)) }
                }
            }
        } else {
            groups.forEach { (title, list) ->
                item(key = title) {
                    Column(Modifier.fillMaxWidth().glass(RoundedCornerShape(22.dp)).padding(12.dp)) {
                        RText(title.uppercase(), size = 11.sp, color = Crimson, spacing = 2.sp)
                        Spacer(Modifier.height(8.dp))
                        LazyRow(horizontalArrangement = Arrangement.spacedBy(14.dp)) {
                            items(list, key = { it.pkg }) { app ->
                                AppIcon(app, size = 52.dp, onLongClick = { a.menu(app) }) { r -> a.open(app, r) }
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun StatCard(title: String, value: String, hist: List<Float>, maxV: Float, modifier: Modifier) {
    Column(modifier.glass(RoundedCornerShape(20.dp), accent = false).padding(14.dp)) {
        RText(title, size = 10.sp, color = Crimson, spacing = 2.sp)
        RText(value, size = 26.sp, weight = FontWeight.SemiBold)
        Spacer(Modifier.height(6.dp))
        LineGraph(hist, Modifier.fillMaxWidth().height(34.dp), maxV = maxV)
    }
}

@Composable
private fun GameCard(app: AppEntry, a: HomeActions) {
    Row(
        Modifier
            .width(170.dp)
            .glass(RoundedCornerShape(20.dp), accent = true)
            .padding(12.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(10.dp)
    ) {
        AppIcon(app, size = 44.dp, showLabel = false, onLongClick = { a.menu(app) }) { r -> a.open(app, r) }
        Column {
            RText(Apps.name(app), size = 13.sp, maxLines = 1, weight = FontWeight.SemiBold)
            RText("TURBO LAUNCH", size = 9.sp, color = Crimson, spacing = 1.sp)
        }
    }
}

@Composable
private fun TacticalHome(a: HomeActions, apps: List<AppEntry>) {
    val ctx = LocalContext.current
    DisposableEffect(Unit) {
        Telemetry.acquire(ctx, true)
        onDispose { Telemetry.release(true) }
    }
    val games = apps.filter { Cfg.b("game:" + it.pkg) }
    Column(
        Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding().padding(horizontal = 16.dp, vertical = 12.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            AnimatedRedmiLogo(Modifier.width(120.dp).clickable { Nav.screen = 1 })
            Spacer(Modifier.weight(1f))
            RText("BEAST MODE", size = 11.sp, color = Crimson, weight = FontWeight.Bold, spacing = 3.sp)
        }
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            StatCard("UI FPS", Telemetry.fps.toString(), Telemetry.fpsHist, 120f, Modifier.weight(1f))
            StatCard("TEMP", f1(Telemetry.tempC) + " C", Telemetry.tempHist, 60f, Modifier.weight(1f))
        }
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            StatCard("RAM", Telemetry.ramPct.toString() + "%", Telemetry.ramHist, 100f, Modifier.weight(1f))
            StatCard(
                "CPU", if (Telemetry.cpuPct < 0) "n/a" else Telemetry.cpuPct.toString() + "%",
                Telemetry.cpuHist, 100f, Modifier.weight(1f)
            )
        }
        RText("GAMES", size = 11.sp, color = Crimson, spacing = 3.sp)
        if (games.isEmpty()) {
            Box(Modifier.fillMaxWidth().glass(RoundedCornerShape(20.dp)).padding(16.dp)) {
                RText("Long-press any app and switch on Mark as game to see it here.", size = 12.sp, color = TextDim)
            }
        } else {
            LazyRow(horizontalArrangement = Arrangement.spacedBy(10.dp)) { items(games, key = { it.pkg }) { GameCard(it, a) } }
        }
        Spacer(Modifier.weight(1f))
        HomeDock(a, apps)
    }
}

@Composable
private fun FolderLayer(a: HomeActions, games: List<AppEntry>) {
    AnimatedVisibility(
        visible = Nav.folderOpen,
        enter = scaleIn(iosSpring(), 0.5f) + fadeIn(),
        exit = scaleOut(iosSpring(), 0.5f) + fadeOut()
    ) {
        Box(
            Modifier.fillMaxSize().background(Color.Black.copy(alpha = 0.55f))
                .clickable(interactionSource = remember { MutableInteractionSource() }, indication = null) { Nav.folderOpen = false },
            contentAlignment = Alignment.Center
        ) {
            Column(
                Modifier.padding(24.dp).glass(RoundedCornerShape(30.dp), accent = true).padding(20.dp)
                    .clickable(interactionSource = remember { MutableInteractionSource() }, indication = null) { },
                verticalArrangement = Arrangement.spacedBy(14.dp)
            ) {
                RText("GAMES", size = 11.sp, color = Crimson, spacing = 3.sp)
                games.chunked(4).forEach { row ->
                    Row(horizontalArrangement = Arrangement.spacedBy(14.dp)) {
                        row.forEach { app ->
                            AppIcon(app, onLongClick = { a.menu(app) }) { r ->
                                Nav.folderOpen = false
                                a.open(app, r)
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun GamePickerLayer(a: HomeActions, games: List<AppEntry>) {
    AnimatedVisibility(visible = Nav.showGames, enter = fadeIn(), exit = fadeOut()) {
        Box(
            Modifier.fillMaxSize().background(Obsidian.copy(alpha = 0.94f))
                .clickable(interactionSource = remember { MutableInteractionSource() }, indication = null) { Nav.showGames = false },
            contentAlignment = Alignment.Center
        ) {
            Column(verticalArrangement = Arrangement.spacedBy(14.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                RText("TURBO GAME SPACE", size = 13.sp, color = Crimson, weight = FontWeight.Bold, spacing = 4.sp)
                if (games.isEmpty()) {
                    RText("No games marked yet. Long-press an app and enable Mark as game.", size = 12.sp, color = TextDim)
                } else {
                    LazyRow(
                        contentPadding = PaddingValues(horizontal = 20.dp),
                        horizontalArrangement = Arrangement.spacedBy(10.dp)
                    ) {
                        items(games, key = { it.pkg }) { app ->
                            Box(Modifier.clickable { Nav.showGames = false; a.open(app, null) }) { GameCard(app, a) }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun VaultLayer(a: HomeActions) {
    AnimatedVisibility(
        visible = Nav.vaultOpen,
        enter = fadeIn() + scaleIn(iosSpring(), 0.85f),
        exit = fadeOut() + scaleOut(iosSpring(), 0.85f)
    ) {
        var tab by remember { mutableIntStateOf(0) }
        Column(
            Modifier.fillMaxSize().background(Obsidian.copy(alpha = 0.97f))
                .pointerInput(Unit) { detectTapGestures { } }
                .statusBarsPadding().navigationBarsPadding().padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                RText("APP VAULT", Modifier.weight(1f), 13.sp, Crimson, FontWeight.Bold, spacing = 3.sp)
                PillButton("LOCK") { Nav.vaultOpen = false }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Chip("Locked apps", tab == 0) { tab = 0 }
                Chip("Add apps", tab == 1) { tab = 1 }
            }
            RText(
                if (tab == 0) "Tap to open - hold to remove from vault" else "Tap an app to hide it in the vault",
                size = 11.sp, color = TextDim
            )
            val all = Apps.list
            val shown = if (tab == 0) all.filter { Cfg.b("vault:" + it.pkg) } else all.filter { !Cfg.b("vault:" + it.pkg) }
            LazyVerticalGrid(
                columns = GridCells.Fixed(4),
                verticalArrangement = Arrangement.spacedBy(14.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                items(shown, key = { it.pkg }) { app ->
                    AppIcon(
                        app,
                        onLongClick = { if (tab == 0) Cfg.put("vault:" + app.pkg, false) }
                    ) { _ ->
                        if (tab == 0) {
                            Nav.vaultOpen = false
                            a.open(app, null)
                        } else {
                            Cfg.put("vault:" + app.pkg, true)
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun IconMenu(app: AppEntry, apps: List<AppEntry>) {
    val ctx = LocalContext.current
    var name by remember(app.pkg) { mutableStateOf(Cfg.s("name:" + app.pkg)) }
    AlertDialog(
        onDismissRequest = { Nav.menuApp = null },
        containerColor = Color(0xFF141414),
        title = { RText(app.label, size = 18.sp, weight = FontWeight.SemiBold) },
        confirmButton = {
            PillButton("SAVE", accent = true) {
                Cfg.put("name:" + app.pkg, name.trim())
                Nav.menuApp = null
            }
        },
        dismissButton = { PillButton("CLOSE") { Nav.menuApp = null } },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(
                    value = name, onValueChange = { name = it }, singleLine = true,
                    label = { Text("Display name") },
                    colors = OutlinedTextFieldDefaults.colors(
                        focusedBorderColor = Crimson, unfocusedBorderColor = Hairline, cursorColor = Crimson,
                        focusedTextColor = Color.White, unfocusedTextColor = Color.White,
                        focusedLabelColor = Crimson
                    )
                )
                val pinned = app.pkg in dockPackages(ctx, apps)
                Row(verticalAlignment = Alignment.CenterVertically) {
                    RText("Pin to dock", Modifier.weight(1f), 14.sp)
                    Switch(checked = pinned, onCheckedChange = { toggleDock(ctx, apps, app.pkg) },
                        colors = SwitchDefaults.colors(checkedTrackColor = Crimson, checkedThumbColor = Color.White))
                }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    RText("Mark as game (Game Space)", Modifier.weight(1f), 14.sp)
                    Switch(checked = Cfg.b("game:" + app.pkg), onCheckedChange = { Cfg.put("game:" + app.pkg, it) },
                        colors = SwitchDefaults.colors(checkedTrackColor = Crimson, checkedThumbColor = Color.White))
                }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    RText("Move to Vault", Modifier.weight(1f), 14.sp)
                    Switch(checked = false, onCheckedChange = {
                        Cfg.put("vault:" + app.pkg, true)
                        Nav.menuApp = null
                    }, colors = SwitchDefaults.colors(checkedTrackColor = Crimson, checkedThumbColor = Color.White))
                }
                PillButton("APP INFO") {
                    ctx.safeStart(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + app.pkg)))
                }
            }
        }
    )
}

// ---------------------------------------------------------------- Lock screen overlay

fun shortcutLabel(id: String) = when (id) {
    "torch" -> "TORCH"
    "camera" -> "CAMERA"
    "phone" -> "PHONE"
    else -> ""
}

private var torchOn = false

fun shortcutAction(ctx: Context, id: String) {
    when (id) {
        "camera" -> ctx.safeStart(Intent(android.provider.MediaStore.INTENT_ACTION_STILL_IMAGE_CAMERA))
        "phone" -> ctx.safeStart(Intent(Intent.ACTION_DIAL))
        "torch" -> try {
            val cm = ctx.getSystemService(android.hardware.camera2.CameraManager::class.java)
            val cid = cm.cameraIdList.firstOrNull()
            if (cid != null) {
                torchOn = !torchOn
                cm.setTorchMode(cid, torchOn)
            }
        } catch (e: Exception) {
            toast(ctx, "Torch unavailable")
        }
    }
}

@Composable
private fun LockScreenLayer(p: Prog, hPx: Float) {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    val vis by remember { derivedStateOf { p.value > 0.001f } }
    val parallax = Cfg.b("perf_parallax")
    DisposableEffect(vis, parallax) {
        val on = vis && parallax
        if (on) MotionHub.acquire(ctx)
        onDispose { if (on) MotionHub.release() }
    }
    if (!vis) return
    val t = nowMillis()
    val pat = if (android.text.format.DateFormat.is24HourFormat(ctx)) "HH:mm" else "h:mm"
    val time = java.text.SimpleDateFormat(pat, Locale.getDefault()).format(java.util.Date(t))
    val date = java.text.SimpleDateFormat("EEEE, d MMMM", Locale.getDefault()).format(java.util.Date(t))
    val tx = if (parallax) MotionHub.tiltX else 0f
    val ty = if (parallax) MotionHub.tiltY else 0f
    val notifs = NotifHolder.items.take(3)

    Box(
        Modifier
            .fillMaxSize()
            .graphicsLayer { translationY = -(1f - p.value) * hPx }
            .background(Brush.verticalGradient(listOf(Obsidian, Color(0xFF14030A))))
            .pointerInput(Unit) {
                detectVerticalDragGestures(
                    onDragEnd = { scope.launch { p.animateTo(if (p.value > 0.7f) 1f else 0f, iosSpring()) } },
                    onDragCancel = { scope.launch { p.animateTo(1f, iosSpring()) } },
                    onVerticalDrag = { change, dy ->
                        change.consume()
                        scope.launch { p.snapTo((p.value + dy / hPx).coerceIn(0f, 1f)) }
                    }
                )
            }
    ) {
        Column(
            Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding().padding(24.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Spacer(Modifier.height(36.dp))
            RText(date.uppercase(), size = 12.sp, color = Crimson, weight = FontWeight.SemiBold, spacing = 3.sp)
            Box(contentAlignment = Alignment.Center) {
                RText(time, Modifier.offset(x = (tx * -18f).dp, y = (ty * 14f).dp), 96.sp, Crimson.copy(alpha = 0.22f), FontWeight.Bold)
                RText(time, Modifier.offset(x = (tx * -6f).dp, y = (ty * 5f).dp), 96.sp, Color.White.copy(alpha = 0.35f), FontWeight.Light)
                RText(time, Modifier.offset(x = (tx * 6f).dp, y = (ty * -4f).dp), 96.sp, Color.White, FontWeight.Light)
            }
            Spacer(Modifier.height(20.dp))
            Box(Modifier.fillMaxWidth().height(130.dp)) {
                if (!Perms.notifListener(ctx)) {
                    Box(Modifier.fillMaxWidth().glass(RoundedCornerShape(20.dp)).padding(16.dp)) {
                        RText("Enable notification access in Settings > Wizard to stack notifications here.", size = 12.sp, color = TextDim)
                    }
                } else if (notifs.isEmpty()) {
                    RText("No notifications", Modifier.align(Alignment.Center), 13.sp, TextDim)
                } else {
                    notifs.forEachIndexed { i, n ->
                        Column(
                            Modifier
                                .fillMaxWidth()
                                .offset(y = (i * 12).dp)
                                .zIndex(-i.toFloat())
                                .graphicsLayer {
                                    val s = 1f - i * 0.05f
                                    scaleX = s
                                    scaleY = s
                                    alpha = 1f - i * 0.25f
                                }
                                .glass(RoundedCornerShape(20.dp), accent = i == 0)
                                .padding(14.dp)
                        ) {
                            RText(n.title.ifBlank { n.pkg }, size = 13.sp, weight = FontWeight.SemiBold, maxLines = 1)
                            RText(n.text, size = 12.sp, color = TextDim, maxLines = 2)
                        }
                    }
                }
            }
            Spacer(Modifier.weight(1f))
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                listOf(Cfg.s("ls_left"), Cfg.s("ls_right")).forEach { id ->
                    Box(
                        Modifier.size(60.dp).glass(CircleShape, accent = true)
                            .clickable(enabled = id != "none") { shortcutAction(ctx, id) },
                        contentAlignment = Alignment.Center
                    ) { RText(shortcutLabel(id), size = 8.sp, weight = FontWeight.Bold, spacing = 1.sp) }
                }
            }
            Spacer(Modifier.height(10.dp))
            RText("Swipe up to close", size = 11.sp, color = TextDim)
        }
    }
}

// ---------------------------------------------------------------- Control Center

private fun readBrightness(ctx: Context): Float =
    Settings.System.getInt(ctx.contentResolver, Settings.System.SCREEN_BRIGHTNESS, 128) / 255f

@Composable
private fun Tile(label: String, on: Boolean, modifier: Modifier, onClick: () -> Unit) {
    Box(
        modifier.height(72.dp).glass(RoundedCornerShape(20.dp), accent = on).clickable { onClick() }.padding(12.dp),
        contentAlignment = Alignment.CenterStart
    ) {
        Column {
            RText(label, size = 13.sp, weight = FontWeight.SemiBold)
            RText(if (on) "ON" else "OFF", size = 10.sp, color = if (on) Crimson else TextDim, spacing = 1.sp)
        }
    }
}

@Composable
private fun ControlCenterLayer(p: Prog, hPx: Float) {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    val vis by remember { derivedStateOf { p.value > 0.001f } }
    if (!vis) return
    var tick by remember { mutableIntStateOf(0) }
    var bright by remember { mutableFloatStateOf(readBrightness(ctx)) }
    val nm = ctx.getSystemService(android.app.NotificationManager::class.java)
    val wifiOn = remember(tick, Nav.resume) {
        try {
            val cm = ctx.getSystemService(android.net.ConnectivityManager::class.java)
            cm.getNetworkCapabilities(cm.activeNetwork)?.hasTransport(android.net.NetworkCapabilities.TRANSPORT_WIFI) == true
        } catch (e: Exception) {
            false
        }
    }
    val btOn = remember(tick, Nav.resume) {
        try {
            ctx.getSystemService(android.bluetooth.BluetoothManager::class.java).adapter?.isEnabled == true
        } catch (e: Exception) {
            false
        }
    }
    val dndOn = remember(tick, Nav.resume) {
        nm.isNotificationPolicyAccessGranted && nm.currentInterruptionFilter != android.app.NotificationManager.INTERRUPTION_FILTER_ALL
    }

    Column(
        Modifier
            .fillMaxSize()
            .graphicsLayer { translationY = -(1f - p.value) * hPx }
            .background(Obsidian.copy(alpha = 0.96f))
            .pointerInput(Unit) {
                detectVerticalDragGestures(
                    onDragEnd = { scope.launch { p.animateTo(if (p.value > 0.7f) 1f else 0f, iosSpring()) } },
                    onDragCancel = { scope.launch { p.animateTo(1f, iosSpring()) } },
                    onVerticalDrag = { change, dy ->
                        change.consume()
                        scope.launch { p.snapTo((p.value + dy / hPx).coerceIn(0f, 1f)) }
                    }
                )
            }
            .statusBarsPadding().navigationBarsPadding().padding(18.dp)
            .verticalScroll(rememberScrollState()),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            RText("CONTROL CENTER", Modifier.weight(1f), 12.sp, Crimson, FontWeight.Bold, spacing = 3.sp)
            PillButton("CLOSE") { scope.launch { p.animateTo(0f, iosSpring()) } }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Tile("Wi-Fi", wifiOn, Modifier.weight(1f)) {
                ctx.safeStart(Intent(Settings.Panel.ACTION_INTERNET_CONNECTIVITY))
            }
            Tile("Bluetooth", btOn, Modifier.weight(1f)) {
                ctx.safeStart(Intent(Settings.ACTION_BLUETOOTH_SETTINGS))
            }
            Tile("DND", dndOn, Modifier.weight(1f)) {
                if (nm.isNotificationPolicyAccessGranted) {
                    nm.setInterruptionFilter(
                        if (dndOn) android.app.NotificationManager.INTERRUPTION_FILTER_ALL
                        else android.app.NotificationManager.INTERRUPTION_FILTER_PRIORITY
                    )
                    tick++
                } else {
                    ctx.safeStart(Intent(Settings.ACTION_NOTIFICATION_POLICY_ACCESS_SETTINGS))
                }
            }
        }
        Column(Modifier.fillMaxWidth().glass(RoundedCornerShape(20.dp)).padding(14.dp)) {
            RText("Brightness", size = 13.sp)
            Slider(
                value = bright,
                onValueChange = {
                    bright = it
                    if (Settings.System.canWrite(ctx)) {
                        Settings.System.putInt(ctx.contentResolver, Settings.System.SCREEN_BRIGHTNESS_MODE, Settings.System.SCREEN_BRIGHTNESS_MODE_MANUAL)
                        Settings.System.putInt(ctx.contentResolver, Settings.System.SCREEN_BRIGHTNESS, (it * 255f).roundToInt().coerceIn(1, 255))
                    } else {
                        val act = ctx as? Activity
                        act?.window?.let { w ->
                            val lp = w.attributes
                            lp.screenBrightness = it.coerceAtLeast(0.02f)
                            w.attributes = lp
                        }
                    }
                },
                colors = SliderDefaults.colors(thumbColor = Crimson, activeTrackColor = Crimson, inactiveTrackColor = Hairline)
            )
            if (!Settings.System.canWrite(ctx)) {
                RText("Only this screen is dimmed until you allow Modify system settings.", size = 10.sp, color = TextDim)
                Spacer(Modifier.height(6.dp))
                PillButton("ALLOW SYSTEM BRIGHTNESS") {
                    ctx.safeStart(Intent(Settings.ACTION_MANAGE_WRITE_SETTINGS, Uri.parse("package:" + ctx.packageName)))
                }
            }
        }
        Column(Modifier.fillMaxWidth().glass(RoundedCornerShape(20.dp)).padding(14.dp)) {
            RText("Night Warmth", size = 13.sp)
            Slider(
                value = Cfg.f("warmth"),
                onValueChange = {
                    Cfg.put("warmth", it)
                    OverlayService.sync(ctx)
                },
                colors = SliderDefaults.colors(thumbColor = Crimson, activeTrackColor = Crimson, inactiveTrackColor = Hairline)
            )
            if (!Settings.canDrawOverlays(ctx)) RText("Needs the Overlay permission (Wizard).", size = 10.sp, color = TextDim)
        }
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            val beast = Cfg.s("mode") == "beast"
            Box(Modifier.weight(1f)) { ModeButton("CHILL iOS MODE", !beast) { Cfg.applyMode(false) } }
            Box(Modifier.weight(1f)) { ModeButton("REDMI BEAST MODE", beast) { Cfg.applyMode(true) } }
        }
        Column(Modifier.fillMaxWidth().glass(RoundedCornerShape(20.dp)).padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            RText("CLIPBOARD HISTORY", size = 10.sp, color = Crimson, spacing = 2.sp)
            if (ClipHistory.items.isEmpty()) {
                RText("Copied text appears here while REDMI OS is in the foreground.", size = 11.sp, color = TextDim)
            }
            ClipHistory.items.forEach { s ->
                Box(
                    Modifier.fillMaxWidth().clip(RoundedCornerShape(12.dp)).background(Color(0xFF1B1B1B))
                        .clickable {
                            val cm = ctx.getSystemService(android.content.ClipboardManager::class.java)
                            cm.setPrimaryClip(android.content.ClipData.newPlainText("redmi", s))
                            toast(ctx, "Copied again")
                        }
                        .padding(10.dp)
                ) { RText(s, size = 12.sp, maxLines = 2) }
            }
        }
    }
}

@Composable
private fun ModeButton(label: String, selected: Boolean, onClick: () -> Unit) {
    Box(
        Modifier.fillMaxWidth().height(52.dp)
            .glass(RoundedCornerShape(18.dp), accent = selected)
            .background(if (selected) Crimson.copy(alpha = 0.35f) else Color.Transparent)
            .clickable { onClick() },
        contentAlignment = Alignment.Center
    ) { RText(label, size = 11.sp, weight = FontWeight.Bold, spacing = 1.sp) }
}
''', "import androidx.compose.ui.draw.clip\n")

# ----------------------------------------------------------------------------------------
# Settings.kt : permissions + wizard + settings screens
# ----------------------------------------------------------------------------------------
kt("Settings.kt", r'''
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
''')

# ----------------------------------------------------------------------------------------
# MainActivity.kt
# ----------------------------------------------------------------------------------------
add(SRC + "MainActivity.kt", r'''
package com.redmi.turbo.os
import androidx.core.graphics.drawable.toBitmap

import android.content.BroadcastReceiver
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.graphics.Color
import android.graphics.drawable.ColorDrawable
import android.os.Bundle
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.core.content.ContextCompat
import androidx.fragment.app.FragmentActivity

class MainActivity : FragmentActivity() {

    private val pkgReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context, intent: Intent) {
            Apps.reload(this@MainActivity)
        }
    }
    private var clipListener: ClipboardManager.OnPrimaryClipChangedListener? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        Cfg.init(this)
        Fonts.load(this)
        enableEdgeToEdge(
            statusBarStyle = SystemBarStyle.dark(Color.TRANSPARENT),
            navigationBarStyle = SystemBarStyle.dark(Color.TRANSPARENT)
        )
        window.setBackgroundDrawable(ColorDrawable(Color.BLACK))
        if (android.os.Build.VERSION.SDK_INT >= 30) {
            window.insetsController?.let { c ->
                c.hide(android.view.WindowInsets.Type.navigationBars())
                c.systemBarsBehavior = android.view.WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
            }
        }
        Apps.reload(this)

        val filter = IntentFilter().apply {
            addAction(Intent.ACTION_PACKAGE_ADDED)
            addAction(Intent.ACTION_PACKAGE_REMOVED)
            addAction(Intent.ACTION_PACKAGE_CHANGED)
            addDataScheme("package")
        }
        ContextCompat.registerReceiver(this, pkgReceiver, filter, ContextCompat.RECEIVER_NOT_EXPORTED)

        val cm = getSystemService(ClipboardManager::class.java)
        val l = ClipboardManager.OnPrimaryClipChangedListener {
            try {
                ClipHistory.add(cm.primaryClip?.getItemAt(0)?.coerceToText(this)?.toString())
            } catch (e: Exception) {
                // clipboard read can be denied; history simply skips this item
            }
        }
        clipListener = l
        cm.addPrimaryClipChangedListener(l)

        handleIntent(intent)
        setContent { RedmiTheme { RedmiOsRoot() } }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        handleIntent(intent)
    }

    private fun handleIntent(i: Intent?) {
        if (i == null) return
        if (i.getBooleanExtra("open_games", false)) {
            Nav.showGames = true
        } else if (i.categories?.contains(Intent.CATEGORY_HOME) == true) {
            Nav.closeAll()
        }
    }

    override fun onResume() {
        super.onResume()
        Nav.resume++
    }

    override fun onStop() {
        Nav.vaultOpen = false
        super.onStop()
    }

    override fun onDestroy() {
        try {
            unregisterReceiver(pkgReceiver)
        } catch (e: Exception) {
            // already unregistered
        }
        clipListener?.let { getSystemService(ClipboardManager::class.java).removePrimaryClipChangedListener(it) }
        super.onDestroy()
    }
}
''')


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()
    for rel, text in FILES.items():
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text if text.endswith("\n") else text + "\n")
    print("REDMI Turbo OS project written to " + os.path.abspath(root) + " (" + str(len(FILES)) + " files).")
    print("Next: git init && git add . && git commit && push, then run the 'Build REDMI Turbo OS' workflow.")


if __name__ == "__main__":
    main()
