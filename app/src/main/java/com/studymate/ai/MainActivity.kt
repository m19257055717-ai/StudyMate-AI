package com.studymate.ai

import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.os.Bundle
import android.provider.Settings
import android.view.Gravity
import android.view.ViewGroup
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import androidx.activity.ComponentActivity
import androidx.activity.result.contract.ActivityResultContracts
import com.google.mlkit.vision.common.InputImage
import com.google.mlkit.vision.text.TextRecognition
import com.google.mlkit.vision.text.chinese.ChineseTextRecognizerOptions
import androidx.core.content.getSystemService

class MainActivity : ComponentActivity() {
    private val imagePicker = registerForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        if (uri != null) recognizeScreenshot(uri)
    }

    private lateinit var status: TextView
    private lateinit var pageText: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        buildScreen()
    }

    override fun onResume() {
        super.onResume()
        updateStatus()
    }

    private fun buildScreen() {
        val padding = (20 * resources.displayMetrics.density).toInt()
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(padding, padding, padding, padding)
            setBackgroundColor(0xFFF5F6F8.toInt())
        }

        val title = TextView(this).apply {
            text = "StudyMate 学习助手"
            textSize = 25f
            setTextColor(0xFF15171A.toInt())
        }
        status = TextView(this).apply {
            textSize = 14f
            setTextColor(0xFF4C5662.toInt())
            setPadding(0, padding / 2, 0, padding)
        }

        root.addView(title)
        root.addView(status)
        root.addView(actionButton("开启页面读取权限") {
            startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))
        })
        root.addView(actionButton("从相册选择题目截图并识别") {
            imagePicker.launch("image/*")
        })
        root.addView(actionButton("读取最近的学习通页面") {
            val text = StudyMateAccessibilityService.instance?.getLatestCapturedText().orEmpty()
            pageText.text = if (text.isBlank()) {
                "没有捕获到学习通页面文字。请先打开学习通进入课程/题目页面，再切回本应用；如果页面是图片，请使用上方的截图 OCR。"
            } else text
        })
        root.addView(actionButton("复制文字") {
            val text = pageText.text.toString()
            if (text.isNotBlank()) {
                getSystemService<ClipboardManager>()?.setPrimaryClip(
                    ClipData.newPlainText("StudyMate 页面文字", text)
                )
                status.text = "已复制。你可以切换到 ChatGPT 粘贴题目。"
            }
        })
        root.addView(actionButton("发送到其他应用") {
            val text = pageText.text.toString()
            if (text.isNotBlank()) {
                val intent = Intent(Intent.ACTION_SEND).apply {
                    type = "text/plain"
                    putExtra(Intent.EXTRA_TEXT, text)
                }
                startActivity(Intent.createChooser(intent, "分享页面文字"))
            }
        })

        pageText = TextView(this).apply {
            text = "读取到的页面文字会显示在这里。"
            textSize = 15f
            setTextColor(0xFF20242A.toInt())
            setPadding(0, padding, 0, padding)
        }
        val scroll = ScrollView(this).apply {
            addView(pageText)
        }
        root.addView(scroll, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f
        ))
        setContentView(root)
    }

    private fun recognizeScreenshot(uri: android.net.Uri) {
        status.text = "正在本机识别截图文字……"
        try {
            val image = InputImage.fromFilePath(this, uri)
            val recognizer = TextRecognition.getClient(
                ChineseTextRecognizerOptions.Builder().build()
            )
            recognizer.process(image)
                .addOnSuccessListener { result ->
                    pageText.text = result.text.ifBlank { "没有识别到文字，请尝试更清晰的截图。" }
                    status.text = "截图已在本机完成中文 OCR，没有上传图片。"
                }
                .addOnFailureListener { error ->
                    status.text = "识别失败：${error.localizedMessage ?: "未知错误"}"
                }
                .addOnCompleteListener {
                    recognizer.close()
                }
        } catch (error: Exception) {
            status.text = "无法读取图片：${error.localizedMessage ?: "未知错误"}"
        }
    }

    private fun actionButton(label: String, action: () -> Unit) =
        Button(this).apply {
            text = label
            gravity = Gravity.CENTER
            setOnClickListener { action() }
            isAllCaps = false
        }

    private fun updateStatus() {
        status.text = if (StudyMateAccessibilityService.instance != null) {
            "页面读取权限已连接。仅缓存学习通可访问文字，内容留在本机内存中。"
        } else {
            "尚未启用页面读取权限。启用后打开学习通，再切回本应用读取最近页面。"
        }
    }
}
