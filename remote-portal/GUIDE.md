# Remote module access: operating guide

Engineers reach customers' PLCs through a WireGuard VPN on the VPS. The portal decides who can reach what.

```
Engineer PC --WireGuard--> VPS (portal) <--WireGuard-- RUT200 or customer PC -- PLCs
```

## Addresses

The portal assigns these, so they never clash:

| Item | Address |
|---|---|
| VPS and portal | `10.50.0.1` (port 8080) |
| Remote module number N | `10.50.1.N` |
| Devices at remote module N | `10.60.N.x`, where x is the last number of the real IP |
| Engineer number M | `10.50.2.M` |

PLCs can use the same real IPs at every remote module. A PLC at `192.168.0.1` on remote module 3 is always `10.60.3.1`. It is also `192.168.0.1` for an engineer whose selected remote module is remote module 3.

## Add a RUT200

The portal has the same steps under **New RUT200 manual**.

1. In the portal, choose **Add remote module** and fill in the client details. Type the RUT200's 10-digit serial number from its label; its setup file works only on that RUT200. Give it a free address in the PLC network, such as `192.168.0.97`.
2. Factory reset the RUT200 **on your desk**, never remotely. A reset erases its internet settings, so you would lose contact with it.
3. Connect your PC to its LAN port, open `http://192.168.1.1`, and set a new password. Use a different one for each router.
4. Set up its internet (SIM, Wi-Fi or WAN) and update the firmware. The internet network must not use the same range as the PLCs. Then install **IPtables NAT extra** from **System > Package Manager**.
5. On the remote module's page, choose **Create setup file** and run the two commands shown there. You can download the same file again later.
6. Wait for **SUCCESS**, then check that the remote module is **Online** in the portal.
7. Restart the RUT200 and check that it comes back online. Then delete the setup file from your PC, because it contains a private key.
8. Recommended: in the RUT200's **Auto Reboot** settings, add a ping reboot so it recovers if its internet hangs.

## Use a customer PC instead of a RUT200

1. Add a remote module with the type **Customer PC** and list every PLC address you need.
2. With the customer's permission, copy the setup file to the PC, double-click it, and click **Yes** when Windows asks.
3. Approve the PC number on the remote module's page.

Limits:
- Only the listed TCP ports work. `102` is Siemens TIA; add others such as `4840` for OPC UA.
- A ping is answered by the PC, not the PLC. The server blocks the ping while the PLC is not replying, within about 2 minutes. This needs port 102 in the list.
- The PC must stay on. The setup turns off sleep while it is plugged in.
- The PC must reach the PLC itself. If its Wi-Fi uses the same range as the PLC network, use a phone hotspot for internet.

To remove it, use the cleanup file described under **Registered PCs**.

## Add an engineer

1. Choose **Add engineer**, set the last day of access, and tick the allowed remote modules.
2. Choose **Download setup file** and send it with the **Engineer PC manual** saved as a PDF.
3. The engineer double-clicks the file. It installs WireGuard and the **NexGen Support** app, then shows a PC number.
4. Approve that number on the engineer's page. They connect and choose a remote module in the app.

## Registered PCs

- Each PC makes its own secret key, which never leaves it. The setup file holds no key, so a copied file cannot connect until you approve that PC too.
- Each engineer and each customer PC module has one approved PC. Approving another one replaces it. For a second PC, add the engineer again under another name.
- Approval lasts until you remove the PC. An engineer also stops at the **Access until** date, which can be years away.
- Running the setup file again on the same PC keeps its approval. A new PC or a Windows reinstall needs a new approval.
- Setup files made before this feature keep working until you approve a PC for that engineer or module.
- The VPN connection is named `nexgenSupport` on every PC. A PC can be an engineer's PC or a customer PC, not both: the last setup file you run decides.
- Each setup file first removes older NexGen connections from the PC, including any active one that leads to this server. Don't run an engineer's file on a customer PC, because that takes its remote module offline.
- The setup window and engineer manual say "VPN" instead of WireGuard. WireGuard still appears in Windows' list of installed apps. If it can't be installed, the reason is in `install-error.txt`, in `C:\ProgramData\RemoteSite` or `C:\Program Files\NexGen Support\private`.
- An administrator of an approved PC could still copy its key. RUT200 setup files do contain a key.
- If the portal's web address changes, download new setup files. PCs that are already set up are not affected.

Gmail and Outlook block `.bat` attachments. Send a private OneDrive or Google Drive link, or use a USB drive.

**Cleanup file:** to remove NexGen completely from an engineer's or customer's PC, download the **cleanup file** from any engineer's or customer PC module's page and double-click it on that PC.

- It removes NexGen Support, customer PC connections, their keys and their PLC forwarding. WireGuard itself stays installed.
- It asks before removing any WireGuard connection it can't recognise, because that may be a different VPN.
- The PC must then run its setup file again and be approved again.
- Don't run it over a remote connection that uses this VPN, because it disconnects you.

**When someone leaves:** open their page, untick **Access enabled**, and save. Their PC is blocked immediately. Expired engineers are blocked automatically within about 30 seconds of midnight, India time.

The file includes the real addresses of the devices listed at the engineer's allowed remote modules, so list every PLC and device on the remote module's page. If these change, the portal shows **Changed, send again** next to the engineer. Download the setup file again and have them run it.

## Status and connection log

- The home page shows whether each remote module is online, and whether each listed device replies. Devices are checked every minute.
- **Connection log** shows who connected, from which address, to which remote module, and for how long. A disconnection can take about 4 minutes to appear.
- For a customer PC, device status works only when port 102 is listed.

## Find things quickly

- **Remote modules and engineers:** search and filter at the top of each list. **Arrange by** groups them by type, group, client, location or status.
- **Groups:** type any name in **Group** on a remote module's page, such as a region or project.
- **Logs:** filter the connection log or activity log, then export only the rows you found.

## Connect TIA Portal

1. Select the remote module in the portal and check its name.
2. Use **Online > Extended go online**, type `PN/IE`, and choose the PC's Wi-Fi or Ethernet adapter.
3. Enter the PLC's real address, such as `192.168.0.1`. If TIA offers to add an IP address, choose **No**.
4. Have someone at the machine before any download.

If the engineer's own network uses the same addresses, use the `10.60.N.x` address or a phone hotspot.

## Open the portal from anywhere

Run `bash enable-public.sh` once on the VPS. It adds HTTPS and phone-code login, then shows the web address. Engineers still need WireGuard to reach any remote module.

- **Use your own domain:** point a name such as `portal.yourcompany.com` to the VPS IP, then run `bash enable-public.sh portal.yourcompany.com`.
- **Lost your phone:** log in to the VPS and run `python3 /opt/remote-portal/app.py setup-2fa`.
- **Turn public access off:** `systemctl disable --now caddy`. The portal still works over WireGuard.

## Maintenance

| Task | How |
|---|---|
| Update the portal | Upload the folder again and run `bash install.sh` |
| Change the admin password | `read -rsp "New password: " P; echo "$P" \| python3 /opt/remote-portal/app.py set-password` |
| View errors | `journalctl -u remote-portal -n 50` |
| Restart | `systemctl restart remote-portal` (VPN connections stay up) |
| Backups | Daily for 30 days in `/var/lib/remote-portal/backups`. They contain private keys. Copy them and `/etc/wireguard/wg1.key` off the server regularly and keep them private |

## Python data collection

Apps on the VPS can read any remote module directly at its `10.60.N.x` address. They are not affected by which remote module engineers select.
