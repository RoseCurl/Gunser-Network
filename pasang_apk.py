#!/usr/bin/env python3
"""Membuat proyek Android GunserNetwork di folder android/."""
import pathlib, re

cfg = pathlib.Path("gunsernetwork/gsrchain/config.yml").read_text()
POOL = re.search(r"name: community\s+address: (gsr1\w+)", cfg).group(1)

def put(p, s):
    f = pathlib.Path("android") / p
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(s)

put("settings.gradle.kts", '''pluginManagement { repositories { google(); mavenCentral(); gradlePluginPortal() } }
dependencyResolutionManagement { repositories { google(); mavenCentral() } }
rootProject.name = "GunserNetwork"
include(":app")
''')
put("build.gradle.kts", '''plugins {
    id("com.android.application") version "8.7.3" apply false
    id("org.jetbrains.kotlin.android") version "2.0.21" apply false
    id("org.jetbrains.kotlin.plugin.compose") version "2.0.21" apply false
}
''')
put("gradle.properties", "android.useAndroidX=true\norg.gradle.jvmargs=-Xmx2g\n")
put("app/build.gradle.kts", '''plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}
android {
    namespace = "network.gunser.app"
    compileSdk = 35
    defaultConfig {
        applicationId = "network.gunser.app"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "0.1-testnet"
    }
    buildFeatures { compose = true }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
}
dependencies {
    implementation(platform("androidx.compose:compose-bom:2024.12.01"))
    implementation("androidx.compose.material3:material3")
    implementation("androidx.activity:activity-compose:1.9.3")
}
''')
put("app/src/main/AndroidManifest.xml", '''<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <uses-permission android:name="android.permission.INTERNET" />
    <application android:label="GunserNetwork" android:icon="@drawable/logo"
        android:allowBackup="false" android:theme="@android:style/Theme.Material.NoActionBar">
        <activity android:name=".MainActivity" android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
''')
paths = [("M28,100a72,72 0,1 0,144 0a72,72 0,1 0,-144 0", 5), ("M135,68a47,47 0,1 0,12 32H102", 15)]
fill = "M100,4l8,34 -8,10 -8,-10zM100,196l-8,-34 8,-10 8,10zM4,76l60,8 -8,11 -37,-6zM196,76l-48,5 3,12 30,-5z"
put("app/src/main/res/drawable/logo.xml",
    '<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="108dp" android:height="108dp" android:viewportWidth="200" android:viewportHeight="200">\n'
    + "".join(f'<path android:pathData="{d}" android:strokeColor="#D4AF62" android:strokeWidth="{w}" />\n' for d, w in paths)
    + f'<path android:pathData="{fill}" android:fillColor="#D4AF62" />\n</vector>\n')

put("app/src/main/java/network/gunser/app/MainActivity.kt", r'''package network.gunser.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import java.net.HttpURLConnection
import java.net.URL
import kotlinx.coroutines.*
import org.json.JSONObject

val Navy = Color(0xFF070D1C)
val CardNavy = Color(0xFF111B31)
val Gold = Color(0xFFE2BF73)
const val POOL = "__POOL__"

fun get(url: String): JSONObject {
    val c = URL(url).openConnection() as HttpURLConnection
    c.connectTimeout = 8000
    c.readTimeout = 8000
    try {
        return JSONObject(c.inputStream.bufferedReader().readText())
    } finally {
        c.disconnect()
    }
}

fun gsr(ugsr: String) = ugsr.toBigDecimal().movePointLeft(6).stripTrailingZeros().toPlainString() + " GSR"

fun balance(node: String, address: String): String {
    val list = get("$node/api/bal/$address").getJSONArray("balances")
    for (i in 0 until list.length()) {
        val coin = list.getJSONObject(i)
        if (coin.getString("denom") == "ugsr") return gsr(coin.getString("amount"))
    }
    return "0 GSR"
}

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val prefs = getSharedPreferences("gsr", MODE_PRIVATE)
        setContent {
            MaterialTheme(colorScheme = darkColorScheme(primary = Gold, background = Navy, surface = CardNavy)) {
                App(prefs.getString("node", "") ?: "") { prefs.edit().putString("node", it).apply() }
            }
        }
    }
}

@Composable
fun Info(title: String, value: String) {
    Card(Modifier.fillMaxWidth(), colors = CardDefaults.cardColors(containerColor = CardNavy)) {
        Column(Modifier.padding(16.dp)) {
            Text(title)
            Text(value, color = Gold, fontSize = 22.sp)
        }
    }
}

@Composable
fun App(saved: String, save: (String) -> Unit) {
    var tab by remember { mutableIntStateOf(0) }
    var node by remember { mutableStateOf(saved) }
    var block by remember { mutableStateOf("Belum terhubung") }
    var supply by remember { mutableStateOf("-") }
    var pool by remember { mutableStateOf("-") }
    var address by remember { mutableStateOf("") }
    var result by remember { mutableStateOf("-") }
    val scope = rememberCoroutineScope()

    LaunchedEffect(node) {
        while (node.startsWith("https://")) {
            try {
                withContext(Dispatchers.IO) {
                    val info = get("$node/rpc/status").getJSONObject("result").getJSONObject("sync_info")
                    val total = get("$node/api/supply").getJSONObject("amount").getString("amount")
                    Triple("Online • Blok #" + info.getString("latest_block_height"), gsr(total), balance(node, POOL))
                }.let { block = it.first; supply = it.second; pool = it.third }
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                block = "Node tidak terjangkau"
                supply = "-"
                pool = "-"
            }
            delay(5000)
        }
    }

    val tabs = listOf("Home" to "⌂", "Mining" to "⛏", "Wallet" to "▣", "Team" to "★", "Profile" to "●")
    Scaffold(
        containerColor = Navy,
        bottomBar = {
            NavigationBar(containerColor = CardNavy) {
                tabs.forEachIndexed { i, t ->
                    NavigationBarItem(selected = tab == i, onClick = { tab = i },
                        icon = { Text(t.second) }, label = { Text(t.first) })
                }
            }
        }
    ) { pad ->
        Column(
            Modifier.padding(pad).padding(16.dp).fillMaxSize().verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(12.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Image(painterResource(R.drawable.logo), "GSR", Modifier.size(110.dp))
            Text("GunserNetwork", color = Gold, fontSize = 26.sp)
            Text("One Network. One Future. • TESTNET")
            when (tab) {
                0 -> {
                    Info("Status jaringan", block)
                    Info("Total supply", supply)
                    Info("Community pool", pool)
                }
                1 -> {
                    Info("Reward dasar", "1 GSR / 24 jam")
                    Button(onClick = {}, enabled = false) { Text("Start Mining") }
                    Text("Aktif setelah wallet di HP tersedia.")
                }
                2 -> {
                    OutlinedTextField(address, { address = it.trim() }, Modifier.fillMaxWidth(), label = { Text("Alamat gsr1...") })
                    Button(onClick = {
                        scope.launch {
                            result = try {
                                require(address.matches(Regex("gsr1[0-9a-z]{38,60}")))
                                withContext(Dispatchers.IO) { balance(node, address) }
                            } catch (e: Exception) {
                                "Gagal: periksa alamat dan node"
                            }
                        }
                    }) { Text("Cek saldo") }
                    Info("Saldo", result)
                }
                3 -> Info("Developer", "YashaDeva")
                else -> {
                    var input by remember { mutableStateOf(node) }
                    OutlinedTextField(input, { input = it }, Modifier.fillMaxWidth(), label = { Text("Alamat node (https://...)") })
                    Button(onClick = { node = input.trim().trimEnd('/'); save(node) }) { Text("Simpan") }
                }
            }
        }
    }
}
'''.replace("__POOL__", POOL))
print("Proyek Android dibuat")
