#!/bin/bash
# Get current UKUI power settings

echo "=== Current UKUI Power Settings ==="
echo ""

# Sleep times
echo "Sleep time on AC: $(gsettings get org.ukui.control-center.power sleep-time-ac) seconds"
echo "Sleep time on Battery: $(gsettings get org.ukui.control-center.power sleep-time-battery) seconds"
echo ""

# Screen black times
echo "Screen black time on AC: $(gsettings get org.ukui.control-center.power screen-black-time-ac) seconds"
echo "Screen black time on Battery: $(gsettings get org.ukui.control-center.power screen-black-time-battery) seconds"
echo ""

# Lid close actions
echo "Lid close action on AC: $(gsettings get org.ukui.control-center.power lid-close-ac-action)"
echo "Lid close action on Battery: $(gsettings get org.ukui.control-center.power lid-close-battery-action)"
echo ""

# Determine current mode based on settings
AC_SLEEP=$(gsettings get org.ukui.control-center.power sleep-time-ac | tr -d "'")

if [ "$AC_SLEEP" -ge 3600 ]; then
    MODE="Performance"
elif [ "$AC_SLEEP" -le 900 ]; then
    MODE="Power Save"
else
    MODE="Balanced"
fi

echo "=== Detected Power Mode: $MODE ==="
echo ""
echo "To change power mode, run:"
echo "  ./set-power-mode.sh performance   # Performance mode"
echo "  ./set-power-mode.sh balanced      # Balanced mode (default)"
echo "  ./set-power-mode.sh powersave     # Power save mode"