#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
[[ $(id -un) == rpi && -s "$HOME/.ssh/authorized_keys" ]] || { echo 'Run as rpi with an installed SSH public key.'; exit 1; }
[[ -n ${SSH_CONNECTION:-} ]] || { echo 'Run from an authenticated SSH session.'; exit 1; }
read -r client _ server _ <<< "$SSH_CONNECTION"
python3 - "$client" "$server" <<'PY'
import ipaddress,sys,re
s=open('config/nftables.conf').read()
lan=ipaddress.IPv4Network(re.search(r'define lan_network = (\S+)',s)[1])
ipaddress.IPv4Address(re.search(r'define prometheus_server = (\S+)',s)[1])
assert all(ipaddress.ip_address(x) in lan for x in sys.argv[1:]), 'SSH addresses outside configured IPv4 LAN'
PY
sudo nft -c -f config/nftables.conf
sudo sshd -t
sudo nft list ruleset
printf 'Confirm you tested key-only SSH in another terminal and reviewed the existing firewall. Existing nftables rules will be replaced. Type YES: '
read -r answer; [[ $answer == YES ]]
sudo cp -an /etc/nftables.conf /etc/nftables.conf.pre-rpi-sensor
sshfile=/etc/ssh/sshd_config.d/00-hardening.conf
backup=$(mktemp)
if sudo test -f "$sshfile"; then sudo cat "$sshfile" > "$backup"; existed=1; else existed=0; fi
restore_ssh() { if (( existed )); then sudo install -m 644 "$backup" "$sshfile"; else sudo rm -f "$sshfile"; fi; rm -f "$backup"; }
sudo install -m 644 config/00-hardening.conf "$sshfile"
if ! sudo sshd -t; then restore_ssh; exit 1; fi
if ! effective=$(sudo sshd -T -C "user=rpi,host=$client,addr=$client,laddr=$server,lport=22"); then restore_ssh; exit 1; fi
for rule in 'permitrootlogin no' 'passwordauthentication no' 'kbdinteractiveauthentication no' 'pubkeyauthentication yes' 'authenticationmethods publickey' 'allowusers rpi'; do
    if ! grep -qxF "$rule" <<< "$effective"; then restore_ssh; echo "Unexpected SSH setting: $rule"; exit 1; fi
done
rm -f "$backup"
sudo systemctl reload ssh
sudo install -m 644 config/nftables.conf /etc/nftables.conf
sudo nft -f /etc/nftables.conf
printf 'Keep this session open. Test a new SSH connection, then type YES to enable firewall at boot: '
read -r answer; [[ $answer == YES ]]
sudo systemctl enable nftables
sudo nft list ruleset
