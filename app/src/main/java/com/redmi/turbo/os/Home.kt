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
