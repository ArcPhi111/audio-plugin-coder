#!/data/data/com.termux/files/usr/bin/bash
# Lists all active connections/devices on your local network

set -euo pipefail

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
BOLD='\033[1m'
RESET='\033[0m'

install_if_missing() {
    local pkg="$1"
    if ! command -v "$pkg" &>/dev/null; then
        echo -e "${YELLOW}Installing $pkg...${RESET}"
        pkg install -y "$pkg" 2>/dev/null
    fi
}

get_network_range() {
    # Get the default network interface and derive CIDR range
    local iface
    iface=$(ip route | awk '/default/ {print $5; exit}')
    if [[ -z "$iface" ]]; then
        iface=$(ip route | awk 'NR==1 {print $3}')
    fi

    local cidr
    cidr=$(ip -o -f inet addr show "$iface" 2>/dev/null | awk '{print $4}' | head -1)
    echo "$cidr"
}

get_local_ip() {
    ip -o -f inet addr show | awk '!/127.0.0.1/ {print $4}' | head -1 | cut -d/ -f1
}

scan_with_nmap() {
    local range="$1"
    echo -e "\n${BOLD}${CYAN}Scanning $range with nmap...${RESET}"
    echo -e "${YELLOW}(This may take 30-60 seconds)${RESET}\n"

    nmap -sn --open "$range" -oG - 2>/dev/null \
        | awk '/Up$/{print $2, $3}' \
        | while read -r ip hostname; do
            hostname="${hostname//[()]/}"
            [[ -z "$hostname" ]] && hostname="unknown"
            printf "  ${GREEN}%-18s${RESET} %s\n" "$ip" "$hostname"
        done
}

scan_with_arp_ping() {
    local range="$1"
    echo -e "\n${BOLD}${CYAN}Pinging subnet $range and reading ARP table...${RESET}"
    echo -e "${YELLOW}(This takes about 10-30 seconds)${RESET}\n"

    # Extract base IP (e.g. 192.168.1) and ping all 254 hosts in background
    local base
    base=$(echo "$range" | cut -d/ -f1 | cut -d. -f1-3)

    for i in $(seq 1 254); do
        ping -c1 -W1 "${base}.${i}" &>/dev/null &
    done
    wait

    # Read ARP cache
    echo -e "  ${BOLD}IP Address         MAC Address         Hostname${RESET}"
    echo -e "  $(printf '%.0s─' {1..60})"
    arp -a 2>/dev/null | grep -v "incomplete" | while read -r line; do
        hostname=$(echo "$line" | awk '{print $1}')
        ip=$(echo "$line" | awk '{print $2}' | tr -d '()')
        mac=$(echo "$line" | awk '{print $4}')
        [[ "$hostname" == "?" ]] && hostname="unknown"
        printf "  ${GREEN}%-18s${RESET} %-20s %s\n" "$ip" "$mac" "$hostname"
    done
}

show_arp_only() {
    echo -e "\n${BOLD}${CYAN}Reading ARP cache (recently seen devices)...${RESET}\n"
    echo -e "  ${BOLD}IP Address         MAC Address         Hostname${RESET}"
    echo -e "  $(printf '%.0s─' {1..60})"
    arp -a 2>/dev/null | while read -r line; do
        hostname=$(echo "$line" | awk '{print $1}')
        ip=$(echo "$line" | awk '{print $2}' | tr -d '()')
        mac=$(echo "$line" | awk '{print $4}')
        [[ "$hostname" == "?" ]] && hostname="unknown"
        printf "  ${GREEN}%-18s${RESET} %-20s %s\n" "$ip" "$mac" "$hostname"
    done
}

# ── Main ─────────────────────────────────────────────────────────────────────

echo -e "\n${BOLD}=== Termux Network Scanner ===${RESET}"
echo -e "Your IP: ${CYAN}$(get_local_ip)${RESET}"

RANGE=$(get_network_range)
if [[ -z "$RANGE" ]]; then
    echo -e "${RED}Could not determine network range. Are you connected to Wi-Fi?${RESET}"
    exit 1
fi
echo -e "Network: ${CYAN}$RANGE${RESET}\n"

# Prefer nmap if available or installable; fall back to ping+arp
if command -v nmap &>/dev/null || pkg list-installed 2>/dev/null | grep -q "^nmap"; then
    install_if_missing nmap
    scan_with_nmap "$RANGE"
else
    echo -e "${YELLOW}nmap not found. For richer results install it:${RESET}"
    echo -e "  ${BOLD}pkg install nmap${RESET}\n"
    scan_with_arp_ping "$RANGE"
fi

echo -e "\n${BOLD}ARP cache (all recently contacted hosts):${RESET}"
show_arp_only

echo -e "\n${GREEN}Done.${RESET}\n"
