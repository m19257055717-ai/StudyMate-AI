package com.studymate.ai

import android.accessibilityservice.AccessibilityService
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo

class StudyMateAccessibilityService : AccessibilityService() {
    override fun onServiceConnected() {
        super.onServiceConnected()
        instance = this
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        // Cache text only from the Chaoxing app, in memory on this device.
        if (event?.packageName?.toString() != TARGET_PACKAGE) return
        if (event.eventType != AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED &&
            event.eventType != AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED) return

        val text = collectVisibleText(rootInActiveWindow)
        if (text.isNotBlank()) {
            lastCapturedText = text
            lastCapturedAt = System.currentTimeMillis()
        }
    }

    override fun onInterrupt() = Unit

    override fun onDestroy() {
        if (instance === this) instance = null
        lastCapturedText = ""
        lastCapturedAt = 0L
        super.onDestroy()
    }

    private fun collectVisibleText(root: AccessibilityNodeInfo?): String {
        if (root == null) return ""
        val output = LinkedHashSet<String>()
        fun walk(node: AccessibilityNodeInfo?) {
            if (node == null || output.sumOf { it.length } >= MAX_CHARS) return
            node.text?.toString()?.trim()?.takeIf { it.isNotEmpty() }?.let(output::add)
            node.contentDescription?.toString()?.trim()?.takeIf { it.isNotEmpty() }?.let(output::add)
            for (index in 0 until node.childCount) {
                walk(node.getChild(index))
                if (output.sumOf { it.length } >= MAX_CHARS) break
            }
        }
        walk(root)
        return output.joinToString("\n").take(MAX_CHARS)
    }

    fun getLatestCapturedText(): String = lastCapturedText

    companion object {
        private const val TARGET_PACKAGE = "com.chaoxing.mobile"
        private const val MAX_CHARS = 20000

        @Volatile
        var instance: StudyMateAccessibilityService? = null
            private set

        @Volatile
        private var lastCapturedText: String = ""

        @Volatile
        var lastCapturedAt: Long = 0L
            private set
    }
}
