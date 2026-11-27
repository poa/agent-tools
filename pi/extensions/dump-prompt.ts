/**
 * Dump System Prompt Command
 * Writes the current effective system prompt to a file and reports a summary.
 * Usage: /dump-prompt [path]   (path optional; default: /tmp/pi-system-prompt.txt)
 * Installed as a global extension alongside status-bar.
 */

import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { writeFileSync } from "node:fs";
import path from "node:path";

// Extract a named section's body (or undefined) from the raw system prompt.
function section(prompt: string, name: string): string | undefined {
	// sections are delimited by <name> ... </name> tags
	const start = prompt.indexOf(`<${name}>`);
	if (start < 0) return undefined;
	const openLen = `<${name}>`.length;
	const rest = prompt.slice(start + openLen);
	const end = rest.indexOf(`</${name}>`);
	return end < 0 ? rest.trim() : rest.slice(0, end).trim();
}

export default function (pi: ExtensionAPI): void {
	pi.registerCommand("dump-prompt", {
		description:
			"Write the current effective system prompt to a file and report a summary",
		handler: async (args, ctx) => {
			const prompt = ctx.getSystemPrompt();
			const outPath = args.trim()
				? path.resolve(ctx.cwd, args.trim())
				: "/tmp/pi-system-prompt.txt";

			try {
				writeFileSync(outPath, prompt, "utf8");
			} catch (err) {
				ctx.ui.notify(`dump-prompt: cannot write ${outPath}: ${String(err)}`, "error");
				return;
			}

			// Report a compact summary of what was written.
			const summary: string[] = [`Prompt written: ${outPath}`];
			summary.push(`Bytes: ${prompt.length}`);
			const toolCount = (section(prompt, "tools")?.match(/^- /gm) ?? []).length;
			const skillCount = (section(prompt, "skills")?.match(/<skill>/g) ?? []).length;
			const instructionCount = (section(prompt, "project_context")?.match(
				/<project_instructions/g
			) ?? []).length;
			summary.push(
				`Sections: preamble, tools, rules, docs, project_context, skills, cwd` +
					`${section(prompt, "ponytail") ? ", ponytail" : ""}` +
					`${section(prompt, "ste") ? ", ste" : ""}` +
					`${section(prompt, "mcp_servers") ? ", mcp_servers" : ""}`
			);
			summary.push(`Tools declared: ${toolCount}; skills: ${skillCount}`);
			if (instructionCount) summary.push(`Project instruction files: ${instructionCount}`);

			ctx.ui.notify(summary.join("  |  "), "info");
		},
	});
}