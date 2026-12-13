package com.fsck.k9.ui.base

import android.graphics.Outline
import android.view.View
import android.view.ViewGroup
import android.view.ViewOutlineProvider
import androidx.core.view.updateLayoutParams
import com.google.android.material.R as MaterialR
import com.google.android.material.color.MaterialColors

private const val CARD_RADIUS_DP = 22
private const val CARD_MARGIN_DP = 8

internal fun View.showCardBackground() {
    setBackgroundColor(MaterialColors.getColor(this, MaterialR.attr.colorSurfaceContainer))
}

/** Shows the view as a rounded card. The values are the window insets it has to stay clear of. */
internal fun View.floatAsCard(left: Int, right: Int, bottom: Int) {
    val density = resources.displayMetrics.density
    val margin = (CARD_MARGIN_DP * density).toInt()

    setBackgroundColor(MaterialColors.getColor(this, MaterialR.attr.colorSurface))
    outlineProvider = object : ViewOutlineProvider() {
        override fun getOutline(view: View, outline: Outline) {
            outline.setRoundRect(0, 0, view.width, view.height, CARD_RADIUS_DP * density)
        }
    }
    clipToOutline = true

    updateLayoutParams<ViewGroup.MarginLayoutParams> {
        leftMargin = left + margin
        rightMargin = right + margin
        bottomMargin = bottom + margin
    }
}
