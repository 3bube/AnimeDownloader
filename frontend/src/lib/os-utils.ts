/**
 * OS detection and utility functions
 */

export type OS = "windows" | "macos" | "linux" | "unknown";

export function detectOS(): OS {
  if (typeof window === "undefined") return "unknown";

  const userAgent = window.navigator.userAgent.toLowerCase();
  const platform = window.navigator.platform.toLowerCase();

  if (platform.includes("win") || userAgent.includes("windows")) {
    return "windows";
  } else if (platform.includes("mac") || userAgent.includes("mac")) {
    return "macos";
  } else if (platform.includes("linux") || userAgent.includes("linux")) {
    return "linux";
  }

  return "unknown";
}

export interface OSInstructions {
  title: string;
  steps: string[];
  command?: string;
  note?: string;
}

export function getOSInstructions(os: OS): OSInstructions {
  switch (os) {
    case "windows":
      return {
        title: "Windows Instructions",
        steps: [
          "Open PowerShell or Command Prompt",
          "Navigate to the AnimeDownloader directory",
          "Run: python server.py",
          "In another terminal, navigate to the frontend folder",
          "Run: npm install (first time only)",
          "Run: npm run dev",
          "Open your browser to http://localhost:3000",
        ],
        command: "python server.py",
        note: "Make sure Python 3.8+ is installed and added to PATH",
      };

    case "macos":
      return {
        title: "macOS Instructions",
        steps: [
          "Open Terminal",
          "Navigate to the AnimeDownloader directory",
          "Run: python3 server.py",
          "In another terminal, navigate to the frontend folder",
          "Run: npm install (first time only)",
          "Run: npm run dev",
          "Open your browser to http://localhost:3000",
        ],
        command: "python3 api_server.py",
        note: "Make sure Python 3.8+ is installed. You may need to install it via Homebrew.",
      };

    case "linux":
      return {
        title: "Linux Instructions",
        steps: [
          "Open Terminal",
          "Navigate to the AnimeDownloader directory",
          "Run: python3 server.py",
          "In another terminal, navigate to the frontend folder",
          "Run: npm install (first time only)",
          "Run: npm run dev",
          "Open your browser to http://localhost:3000",
        ],
        command: "python3 api_server.py",
        note: "Make sure Python 3.8+ and Node.js are installed. Use your distribution's package manager.",
      };

    default:
      return {
        title: "General Instructions",
        steps: [
          "Install Python 3.8+ and Node.js",
          "Navigate to the AnimeDownloader directory",
          "Run the API server: python server.py (or python3)",
          "In another terminal, navigate to the frontend folder",
          "Install dependencies: npm install",
          "Run the frontend: npm run dev",
          "Open your browser to http://localhost:3000",
        ],
      };
  }
}
