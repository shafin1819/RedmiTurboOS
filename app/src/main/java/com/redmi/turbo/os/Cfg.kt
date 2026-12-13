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
