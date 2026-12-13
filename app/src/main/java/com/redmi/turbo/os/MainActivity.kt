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
