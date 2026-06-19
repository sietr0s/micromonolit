/**
 * Settings management for ~/.rlm/settings.json
 * Stores custom model configurations with provider-specific settings.
 */

import * as fs from "node:fs";
import * as path from "node:path";
import * as os from "node:os";

export interface GenerationConfig {
	timeout?: number;
	samplingParams?: {
		temperature?: number;
		top_p?: number;
		max_tokens?: number;
	};
	maxRetries?: number;
	enableCacheControl?: boolean;
	contextWindowSize?: number;
	modalities?: {
		image?: boolean;
	};
}

export interface ModelProviderConfig {
	id: string;
	name: string;
	description?: string;
	envKey: string;
	baseUrl: string;
	generationConfig?: GenerationConfig;
}

export interface Settings {
	env?: Record<string, string>;
	modelProviders?: Record<string, ModelProviderConfig[]>;
	$version?: number;
}

const SETTINGS_PATH = path.join(os.homedir(), ".rlm", "settings.json");

/** Load settings from ~/.rlm/settings.json */
export function loadSettings(): Settings {
	if (!fs.existsSync(SETTINGS_PATH)) {
		return { $version: 1 };
	}
	try {
		const content = fs.readFileSync(SETTINGS_PATH, "utf-8");
		const settings: Settings = JSON.parse(content);
		return settings;
	} catch {
		return { $version: 1 };
	}
}

/** Save settings to ~/.rlm/settings.json */
export function saveSettings(settings: Settings): void {
	try {
		if (!fs.existsSync(path.dirname(SETTINGS_PATH))) {
			fs.mkdirSync(path.dirname(SETTINGS_PATH), { recursive: true });
		}
		fs.writeFileSync(SETTINGS_PATH, JSON.stringify(settings, null, 2), "utf-8");
	} catch {
		// Best-effort save
	}
}

/** Get custom model configs for a provider from settings */
export function getCustomModelConfigs(provider: string): ModelProviderConfig[] {
	const settings = loadSettings();
	return settings.modelProviders?.[provider] || [];
}

/** Check if a provider has custom configs in settings */
export function hasCustomProvider(provider: string): boolean {
	const settings = loadSettings();
	return !!settings.modelProviders?.[provider];
}

/** Get environment variables from settings */
export function getEnvFromSettings(): Record<string, string> {
	const settings = loadSettings();
	return settings.env || {};
}
