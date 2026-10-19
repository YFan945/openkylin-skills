#!/bin/bash
# Set UKUI power mode
# Usage: ./set-power-mode.sh [performance|balanced|powersave]

MODE="${1:-balanced}"

case "$MODE" in
    performance)
        # Performance mode - shorter delays, more aggressive
        gsettings set org.ukui.control-center.power sleep-time-ac 3600      # 1 hour
        gsettings set org.ukui.control-center.power sleep-time-battery 1800 # 30 min
        gsettings set org.ukui.control-center.power screen-black-time-ac 1200 # 20 min
        gsettings set org.ukui.control-center.power screen-black-time-battery 600 # 10 min
        echo "Set to Performance mode"
        ;;
    balanced)
        # Balanced mode - default reasonable settings
        gsettings set org.ukui.control-center.power sleep-time-ac 1800      # 30 min
        gsettings set org.ukui.control-center.power sleep-time-battery 900  # 15 min
        gsettings set org.ukui.control-center.power screen-black-time-ac 600 # 10 min
        gsettings set org.ukui.control-center.power screen-black-time-battery 300 # 5 min
        echo "Set to Balanced mode"
        ;;
    powersave)
        # Power save mode - aggressive power saving
        gsettings set org.ukui.control-center.power sleep-time-ac 900       # 15 min
        gsettings set org.ukui.control-center.power sleep-time-battery 600  # 10 min
        gsettings set org.ukui.control-center.power screen-black-time-ac 300 # 5 min
        gsettings set org.ukui.control-center.power screen-black-time-battery 180 # 3 min
        echo "Set to Power Save mode"
        ;;
    *)
        echo "Invalid mode: $MODE"
        echo "Usage: $0 [performance|balanced|powersave]"
        exit 1
        ;;
esac

# Also set lid close actions appropriately
if [ "$MODE" = "powersave" ]; then
    gsettings set org.ukui.control-center.power lid-close-ac-action suspend
    gsettings set org.ukui.control-center.power lid-close-battery-action suspend
else
    gsettings set org.ukui.control-center.power lid-close-ac-action suspend
    gsettings set org.ukui.control-center.power lid-close-battery-action suspend
fi

echo "Power mode configuration complete."