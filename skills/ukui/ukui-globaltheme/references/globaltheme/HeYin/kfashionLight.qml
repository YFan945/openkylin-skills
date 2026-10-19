import QtQml 2.15
import QtQuick 2.15
import org.ukui.quick.platform 1.0
DtThemeDefinition {
    id: dtTheme
    property color alternateBaseActive: kGray2
    property color alternateBaseDisable: kGray2
    property color alternateBaseInactive: kGray2
    property color baseActive: kGray0
    property color baseDisable: kGray1
    property color baseInactive: kGray1
    property color brightTextActive: kFontStrong
    property color brightTextDisable: kFontStrong
    property color brightTextInactive: kFontStrong
    property color buttonActive: kGray6
    property color buttonDisable: kGray4
    property color buttonInactive: kGray6
    property color buttonTextActive: kFontPrimary
    property color buttonTextDisable: kFontPrimaryDisable
    property color buttonTextInactive: kFontPrimary
    property color darkActive: kBlack
    property color darkDisable: kGray16
    property color darkInactive: kBlack
    property color highlightActive: kBrandNormal
    property color highlightDisable: kBrandDisable
    property color highlightedTextActive: kFontWhite
    property color highlightedTextDisable: kFontWhiteDisable
    property color highlightedTextInactive: kFontWhite
    property color highlightInactive: kBrandNormal
    property color kBlack: Qt.rgba(0/255, 0/255, 0/255, 1)
    property color kBrand1: Qt.rgba(62/255, 118/255, 247/255, 1)
    property color kBrand2: Qt.rgba(137/255, 38/255, 235/255, 1)
    property color kBrand3: Qt.rgba(228/255, 74/255, 232/255, 1)
    property color kBrand4: Qt.rgba(242/255, 181/255, 39/255, 1)
    property color kBrand5: Qt.rgba(20/255, 166/255, 33/255, 1)
    property color kBrand6: Qt.rgba(240/255, 73/255, 67/255, 1)
    property color kBrand7: Qt.rgba(250/255, 125/255, 15/255, 1)
    property color kBrand8: Qt.rgba(54/255, 118/255, 245/255, 1)
    property color kBrand9: Qt.rgba(6/255, 192/255, 199/255, 1)
    property var kBrandClick : GradientColor {
        gradientDeg : 450
        gradientStart : Qt.rgba(255/255, 255/255, 255/255, 0.2)
        gradientEnd : Qt.rgba(0/255, 0/255, 0/255, 0.2)
        gradientBackground : Qt.rgba(114/255, 46/255, 209/255, 1)
    }
    property color kBrandDisable: Qt.rgba(114/255, 46/255, 209/255, 0.4)
    property color kBrandFocus: kFontStrong
    property var kBrandHover : GradientColor {
        gradientDeg : 450
        gradientStart : Qt.rgba(255/255, 255/255, 255/255, 0.1)
        gradientEnd : Qt.rgba(0/255, 0/255, 0/255, 0.1)
        gradientBackground : Qt.rgba(114/255, 46/255, 209/255, 1)
    }
    property color kBrandNormal: kBrand2
    property var kComponentAlphaClick : GradientColor {
        gradientDeg : 450
        gradientStart : Qt.rgba(255/255, 255/255, 255/255, 0.2)
        gradientEnd : Qt.rgba(0/255, 0/255, 0/255, 0.2)
        gradientBackground : Qt.rgba(0/255, 0/255, 0/255, 0.15)
    }
    property color kComponentAlphaDisable: kGrayAlpha2
    property var kComponentAlphaHover : GradientColor {
        gradientDeg : 450
        gradientStart : Qt.rgba(255/255, 255/255, 255/255, 0.1)
        gradientEnd : Qt.rgba(0/255, 0/255, 0/255, 0.1)
        gradientBackground : Qt.rgba(0/255, 0/255, 0/255, 0.1)
    }
    property color kComponentAlphaNormal: kGrayAlpha3
    property var kComponentClick : GradientColor {
        gradientDeg : 450
        gradientStart : Qt.rgba(255/255, 255/255, 255/255, 0.2)
        gradientEnd : Qt.rgba(0/255, 0/255, 0/255, 0.2)
        gradientBackground : Qt.rgba(230/255, 230/255, 230/255, 1)
    }
    property color kComponentDisable: kGray4
    property var kComponentHover : GradientColor {
        gradientDeg : 450
        gradientStart : Qt.rgba(255/255, 255/255, 255/255, 0.1)
        gradientEnd : Qt.rgba(0/255, 0/255, 0/255, 0.1)
        gradientBackground : Qt.rgba(230/255, 230/255, 230/255, 1)
    }
    property color kComponentInputAlpha: kGray0
    property color kComponentInput: kGray0
    property color kComponentNormal: kGray6
    property var kComponentSelectedAlphaClick : GradientColor {
        gradientDeg : 450
        gradientStart : Qt.rgba(255/255, 255/255, 255/255, 0.2)
        gradientEnd : Qt.rgba(0/255, 0/255, 0/255, 0.2)
        gradientBackground : Qt.rgba(0/255, 0/255, 0/255, 0.15)
    }
    property color kComponentSelectedAlphaDisable: kGrayAlpha2
    property var kComponentSelectedAlphaHover : GradientColor {
        gradientDeg : 450
        gradientStart : Qt.rgba(255/255, 255/255, 255/255, 0.1)
        gradientEnd : Qt.rgba(0/255, 0/255, 0/255, 0.1)
        gradientBackground : Qt.rgba(0/255, 0/255, 0/255, 0.1)
    }
    property color kComponentSelectedAlphaNormal: kGrayAlpha3
    property var kComponentSelectedClick : GradientColor {
        gradientDeg : 450
        gradientStart : Qt.rgba(255/255, 255/255, 255/255, 0.2)
        gradientEnd : Qt.rgba(0/255, 0/255, 0/255, 0.2)
        gradientBackground : Qt.rgba(230/255, 230/255, 230/255, 1)
    }
    property color kComponentSelectedDisable: kGray4
    property var kComponentSelectedHover : GradientColor {
        gradientDeg : 450
        gradientStart : Qt.rgba(255/255, 255/255, 255/255, 0.1)
        gradientEnd : Qt.rgba(0/255, 0/255, 0/255, 0.1)
        gradientBackground : Qt.rgba(230/255, 230/255, 230/255, 1)
    }
    property color kComponentSelectedNormal: kGray6
    property var kContainAlphaClick : GradientColor {
        gradientDeg : 450
        gradientStart : Qt.rgba(255/255, 255/255, 255/255, 0.2)
        gradientEnd : Qt.rgba(0/255, 0/255, 0/255, 0.2)
        gradientBackground : Qt.rgba(0/255, 0/255, 0/255, 0.08)
    }
    property var kContainAlphaHover : GradientColor {
        gradientDeg : 450
        gradientStart : Qt.rgba(255/255, 255/255, 255/255, 0.1)
        gradientEnd : Qt.rgba(0/255, 0/255, 0/255, 0.2)
        gradientBackground : Qt.rgba(0/255, 0/255, 0/255, 0.05)
    }
    property var kContainClick : GradientColor {
        gradientDeg : 450
        gradientStart : Qt.rgba(255/255, 255/255, 255/255, 0.2)
        gradientEnd : Qt.rgba(0/255, 0/255, 0/255, 0.2)
        gradientBackground : Qt.rgba(246/255, 246/255, 246/255, 1)
    }
    property color kContainGeneralAlphaNormal: kGrayAlpha0
    property color kContainGeneralInactive: kGray0
    property color kContainGeneralNormal: kGray0
    property var kContainHover : GradientColor {
        gradientDeg : 450
        gradientStart : Qt.rgba(255/255, 255/255, 255/255, 0.1)
        gradientEnd : Qt.rgba(0/255, 0/255, 0/255, 0.1)
        gradientBackground : Qt.rgba(246/255, 246/255, 246/255, 1)
    }
    property color kContainSecondaryAlphaNormal: kGrayAlpha12
    property color kContainSecondaryInactive: kGray2
    property color kContainSecondaryNormal: kGray2
    property color kDivider: kGrayAlpha3
    property var kErrorClick : GradientColor {
        gradientDeg : 450
        gradientStart : Qt.rgba(255/255, 255/255, 255/255, 0.2)
        gradientEnd : Qt.rgba(0/255, 0/255, 0/255, 0.2)
        gradientBackground : Qt.rgba(236/255, 51/255, 76/255, 1)
    }
    property color kErrorDisable: Qt.rgba(236/255, 51/255, 76/255, 0.4)
    property var kErrorHover : GradientColor {
        gradientDeg : 450
        gradientStart : Qt.rgba(255/255, 255/255, 255/255, 0.1)
        gradientEnd : Qt.rgba(0/255, 0/255, 0/255, 0.1)
        gradientBackground : Qt.rgba(236/255, 51/255, 76/255, 1)
    }
    property color kErrorNormal: kRed1
    property color kFontPlaceholderTextDisable: Qt.rgba(0/255, 0/255, 0/255, 0.3)
    property color kFontPlaceholderText: Qt.rgba(0/255, 0/255, 0/255, 0.5)
    property color kFontPrimaryDisable: Qt.rgba(0/255, 0/255, 0/255, 0.35)
    property color kFontPrimary: Qt.rgba(0/255, 0/255, 0/255, 0.85)
    property color kFontSecondaryDisable: Qt.rgba(0/255, 0/255, 0/255, 0.3)
    property color kFontSecondary: Qt.rgba(0/255, 0/255, 0/255, 0.65)
    property color kFontStrong: Qt.rgba(0/255, 0/255, 0/255, 1)
    property color kFontWhiteDisable: Qt.rgba(255/255, 255/255, 255/255, 0.75)
    property color kFontWhitePlaceholderTextDisable: Qt.rgba(255/255, 255/255, 255/255, 0.3)
    property color kFontWhitePlaceholderText: Qt.rgba(255/255, 255/255, 255/255, 0.35)
    property color kFontWhite: Qt.rgba(255/255, 255/255, 255/255, 1)
    property color kFontWhiteSecondaryDisable: Qt.rgba(255/255, 255/255, 255/255, 0.45)
    property color kFontWhiteSecondary: Qt.rgba(255/255, 255/255, 255/255, 0.65)
    property color kGray0: Qt.rgba(255/255, 255/255, 255/255, 1)
    property color kGray10: Qt.rgba(185/255, 185/255, 185/255, 1)
    property color kGray11: Qt.rgba(175/255, 175/255, 175/255, 1)
    property color kGray12: Qt.rgba(165/255, 165/255, 165/255, 1)
    property color kGray13: Qt.rgba(115/255, 115/255, 115/255, 1)
    property color kGray14: Qt.rgba(102/255, 102/255, 102/255, 1)
    property color kGray15: Qt.rgba(77/255, 77/255, 77/255, 1)
    property color kGray16: Qt.rgba(64/255, 64/255, 64/255, 1)
    property color kGray17: Qt.rgba(38/255, 38/255, 38/255, 1)
    property color kGray1: Qt.rgba(250/255, 250/255, 250/255, 1)
    property color kGray2: Qt.rgba(246/255, 246/255, 246/255, 1)
    property color kGray3: Qt.rgba(242/255, 242/255, 242/255, 1)
    property color kGray4: Qt.rgba(238/255, 238/255, 238/255, 1)
    property color kGray5: Qt.rgba(235/255, 235/255, 235/255, 1)
    property color kGray6: Qt.rgba(230/255, 230/255, 230/255, 1)
    property color kGray7: Qt.rgba(220/255, 220/255, 220/255, 1)
    property color kGray8: Qt.rgba(210/255, 210/255, 210/255, 1)
    property color kGray9: Qt.rgba(200/255, 200/255, 200/255, 1)
    property color kGrayAlpha0: Qt.rgba(0/255, 0/255, 0/255, 0)
    property color kGrayAlpha10: Qt.rgba(0/255, 0/255, 0/255, 0.35)
    property color kGrayAlpha11: Qt.rgba(0/255, 0/255, 0/255, 0.55)
    property color kGrayAlpha12: Qt.rgba(0/255, 0/255, 0/255, 0.03)
    property color kGrayAlpha13: Qt.rgba(0/255, 0/255, 0/255, 0.4)
    property color kGrayAlpha1: Qt.rgba(0/255, 0/255, 0/255, 0.05)
    property color kGrayAlpha2: Qt.rgba(0/255, 0/255, 0/255, 0.08)
    property color kGrayAlpha3: Qt.rgba(0/255, 0/255, 0/255, 0.1)
    property color kGrayAlpha4: Qt.rgba(0/255, 0/255, 0/255, 0.15)
    property color kGrayAlpha5: Qt.rgba(0/255, 0/255, 0/255, 0.18)
    property color kGrayAlpha6: Qt.rgba(0/255, 0/255, 0/255, 0.2)
    property color kGrayAlpha7: Qt.rgba(0/255, 0/255, 0/255, 0.25)
    property color kGrayAlpha8: Qt.rgba(0/255, 0/255, 0/255, 0.28)
    property color kGrayAlpha9: Qt.rgba(0/255, 0/255, 0/255, 0.3)
    property color kGreen1: Qt.rgba(101/255, 233/255, 68/255, 1)
    property color kLineBrandClick: Qt.rgba(55/255, 144/255, 250/255, 0)
    property color kLineBrandDisable: Qt.rgba(55/255, 144/255, 250/255, 0)
    property color kLineBrandHover: Qt.rgba(55/255, 144/255, 250/255, 0)
    property color kLineBrandNormal: Qt.rgba(55/255, 144/255, 250/255, 0)
    property color kLineComponentClick: kGrayAlpha0
    property color kLineComponentDisable: kGrayAlpha0
    property color kLineComponentHover: kGrayAlpha0
    property color kLineComponentNormal: kGrayAlpha0
    property color kLineDisable: kGrayAlpha1
    property color kLineInputClick: kGrayAlpha0
    property color kLineInputDisable: kGrayAlpha0
    property color kLineInputHover: kGrayAlpha0
    property color kLineInputNormal: kGrayAlpha0
    property color kLineMenu: kGrayAlpha3
    property color kLineNormal: kGrayAlpha3
    property color kLineSelectboxClick: kGrayAlpha3
    property color kLineSelectboxDisable: kGrayAlpha1
    property color kLineSelectboxHover: kGrayAlpha3
    property color kLineSelectboxNormal: kGrayAlpha3
    property color kLineSelectboxSelected: kGrayAlpha3
    property color kLineWindowActive: kGrayAlpha3
    property color kLineWindowInactive: kGrayAlpha3
    property color kMenu: kGray2
    property color kModalMask: Qt.rgba(0/255, 0/255, 0/255, 0.2)
    property color kOrange1: Qt.rgba(255/255, 202/255, 79/255, 1)
    property color kRed1: Qt.rgba(236/255, 51/255, 76/255, 1)
    property var kShadowMenu : ShadowData {
        xOffset :  0
        yOffset :  4
        blurRadius :  20
        spread :  0
        shadowColor : Qt.rgba(0/255, 0/255, 0/255, 0.2)
        isMultiShadow : false
    }
    property var kShadowMin : ShadowData {
        xOffset :  0
        yOffset :  0
        blurRadius :  2
        spread :  0
        shadowColor : Qt.rgba(0/255, 0/255, 0/255, 0.2)
        isMultiShadow : false
    }
    property var kShadowPrimaryActive : ShadowData {
        xOffset :  0
        yOffset :  30
        blurRadius :  100
        spread :  0
        shadowColor : Qt.rgba(0/255, 0/255, 0/255, 0.4)
        isMultiShadow : false
    }
    property var kShadowPrimaryInactive : ShadowData {
        xOffset :  0
        yOffset :  30
        blurRadius :  100
        spread :  0
        shadowColor : Qt.rgba(0/255, 0/255, 0/255, 0.25)
        isMultiShadow : false
    }
    property var kShadowSecondaryActive : ShadowData {
        xOffset :  0
        yOffset :  10
        blurRadius :  40
        spread :  0
        shadowColor : Qt.rgba(0/255, 0/255, 0/255, 0.25)
        isMultiShadow : false
    }
    property var kShadowSecondaryInactive : ShadowData {
        xOffset :  0
        yOffset :  10
        blurRadius :  40
        spread :  0
        shadowColor : Qt.rgba(0/255, 0/255, 0/255, 0.15)
        isMultiShadow : false
    }
    property var kSuccessClick : GradientColor {
        gradientDeg : 450
        gradientStart : Qt.rgba(255/255, 255/255, 255/255, 0.2)
        gradientEnd : Qt.rgba(0/255, 0/255, 0/255, 0.2)
        gradientBackground : Qt.rgba(101/255, 233/255, 68/255, 1)
    }
    property color kSuccessDisable: Qt.rgba(101/255, 233/255, 68/255, 0.4)
    property var kSuccessHover : GradientColor {
        gradientDeg : 450
        gradientStart : Qt.rgba(255/255, 255/255, 255/255, 0.1)
        gradientEnd : Qt.rgba(0/255, 0/255, 0/255, 0.1)
        gradientBackground : Qt.rgba(101/255, 233/255, 68/255, 1)
    }
    property color kSuccessNormal: kGreen1
    property var kWarningClick : GradientColor {
        gradientDeg : 450
        gradientStart : Qt.rgba(255/255, 255/255, 255/255, 0.2)
        gradientEnd : Qt.rgba(0/255, 0/255, 0/255, 0.2)
        gradientBackground : Qt.rgba(255/255, 202/255, 79/255, 1)
    }
    property color kWarningDisable: Qt.rgba(255/255, 202/255, 79/255, 0.4)
    property var kWarningHover : GradientColor {
        gradientDeg : 450
        gradientStart : Qt.rgba(255/255, 255/255, 255/255, 0.1)
        gradientEnd : Qt.rgba(0/255, 0/255, 0/255, 0.1)
        gradientBackground : Qt.rgba(255/255, 202/255, 79/255, 1)
    }
    property color kWarningNormal: kOrange1
    property color kWhite: Qt.rgba(255/255, 255/255, 255/255, 1)
    property color lightActive: kWhite
    property color lightDisable: kGray1
    property color lightInactive: kWhite
    property color linkActive: kBrandNormal
    property color linkDisable: kBrandDisable
    property color linkInactive: kBrandNormal
    property var linkvisitedActive: kBrandClick
    property color linkvisitedDisable: kBrandDisable
    property var linkvisitedInactive: kBrandClick
    property color midActive: kGray13
    property color midDisable: kGray14
    property color midInactive: kGray13
    property color midLightActive: kGray7
    property color midLightDisable: kGray6
    property color midLightInactive: kGray7
    property color noRoleActive: kGray1
    property color noRoleDisable: kGray5
    property color noRoleInactive: kGray1
    property color placeholdertextActive: kFontPlaceholderText
    property color placeholdertextDisable: kFontPlaceholderTextDisable
    property color placeholdertextInactive: kFontPlaceholderText
    property color shadowActive: Qt.rgba(0/255, 0/255, 0/255, 0.4)
    property color shadowDisable: Qt.rgba(0/255, 0/255, 0/255, 0.25)
    property color shadowInactive: Qt.rgba(0/255, 0/255, 0/255, 0.25)
    property color textActive: kFontPrimary
    property color textDisable: kFontPrimaryDisable
    property color textInactive: kFontPrimary
    property color toolTipBaseActive: kGray0
    property color toolTipBaseDisable: kGray0
    property color toolTipBaseInactive: kGray0
    property color toolTipTextActive: kFontPrimary
    property color toolTipTextDisable: kFontPrimaryDisable
    property color toolTipTextInactive: kFontPrimaryDisable
    property color windowActive: kGray2
    property color windowDisable: kGray3
    property color windowInactive: kGray2
    property color windowTextActive: kFontPrimary
    property color windowTextDisable: kFontPrimaryDisable
    property color windowTextInactive: kFontSecondaryDisable
}
