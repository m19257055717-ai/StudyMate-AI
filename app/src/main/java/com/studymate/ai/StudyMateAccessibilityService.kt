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
        // No background collection. Text is read only after the user taps the button.
    }

    override fun onInterrupt() = Unit

    override fun onDestroy() {
        if (instance === this) instance = null
        super.onDestroy()
    }

    fun readCurrentPageText(): String {
        val root = rootInActiveWindow ?: return ""
        val output = LinkedHashSet<String>()
        fun walk(node: AccessibilityNodeInfo?) {
            if (node == null || output.sumOf { it.length } >= MAX_CHARS) return
            val text = node.text?.toString()?.trim().orEmpty()
            val description = node.contentDescription?.toString()?.trim().orEmpty()
            if (text.isNotEmpty()) output.add(text)
            if (description.isNotEmpty()) output.add(description)
            for (index in 0 until node.childCount) {
                walk(node.getChild(index))
                if (output.sumOf { it.length } >= MAX_CHARS) break
            }
        }
        walk(root)
        return output.joinToString("\n").take(MAX_CHARS)
    }

    companion object {
        private const val MAX_CHARS = 20000
        @Volatile
        var instance: StudyMateAccessibilityService? = null
            private set
    }
}
