/**
 * Notify when Pi is done and waiting for input.
 *
 * Fires on `agent_settled`, which runs only after the whole run settles
 * (retries, compaction, queued follow-ups). Sends a native terminal
 * notification, depending on the terminal:
 *   - OSC 777: Ghostty, iTerm2, WezTerm, rxvt-unicode
 *   - OSC 99: Kitty
 *   - Windows toast: Windows Terminal (WSL)
 */

import { execFile } from "node:child_process";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

// A PowerShell single-quoted string: a quote is escaped by doubling it.
function psQuote(s: string): string {
	return `'${s.replace(/'/g, "''")}'`;
}

function windowsToastScript(title: string, body: string): string {
	const type = "Windows.UI.Notifications";
	const mgr = `[${type}.ToastNotificationManager, ${type}, ContentType = WindowsRuntime]`;
	const template = `[${type}.ToastTemplateType]::ToastText01`;
	const toast = `[${type}.ToastNotification]::new($xml)`;
	return [
		`${mgr} > $null`,
		`$xml = [${type}.ToastNotificationManager]::GetTemplateContent(${template})`,
		`$xml.GetElementsByTagName('text').Item(0).AppendChild($xml.CreateTextNode(${psQuote(body)})) > $null`,
		`[${type}.ToastNotificationManager]::CreateToastNotifier(${psQuote(title)}).Show(${toast})`,
	].join("; ");
}

// Control characters would end the escape sequence early; ";" separates OSC 777 fields.
function oscText(s: string, dropSemicolons = false): string {
	const clean = s.replace(/[\x00-\x1f\x7f]/g, " ");
	return dropSemicolons ? clean.replace(/;/g, ",") : clean;
}

function notifyOSC777(title: string, body: string): void {
	process.stdout.write(`\x1b]777;notify;${oscText(title, true)};${oscText(body)}\x07`);
}

function notifyOSC99(title: string, body: string): void {
	process.stdout.write(`\x1b]99;i=1:d=0;${oscText(title)}\x1b\\`);
	process.stdout.write(`\x1b]99;i=1:p=body;${oscText(body)}\x1b\\`);
}

function notifyWindows(title: string, body: string): void {
	// No powershell.exe (WSL without Windows interop) or a failed toast: skip it, never break the session.
	execFile("powershell.exe", ["-NoProfile", "-Command", windowsToastScript(title, body)], () => {});
}

function notify(title: string, body: string): void {
	if (process.env.WT_SESSION) {
		notifyWindows(title, body);
	} else if (process.env.KITTY_WINDOW_ID) {
		notifyOSC99(title, body);
	} else {
		notifyOSC777(title, body);
	}
}

export default function (pi: ExtensionAPI) {
	pi.on("agent_settled", async () => {
		notify("Pi", "Ready for input");
	});
}