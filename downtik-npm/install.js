// postinstall.js — Download binary sesuai platform user
// Agar npm package bisa support Windows/Mac/Linux

const https = require("https");
const fs = require("fs");
const path = require("path");
const { execSync } = require("child_process");

const PKG_VERSION = "1.0.0";
const GITHUB_REPO = "username/tiktokscrapevideo2";
const BIN_DIR = path.join(__dirname, "bin");
const DEST = path.join(BIN_DIR, process.platform === "win32" ? "downtik.exe" : "downtik");

function getPlatformBinary() {
  const platform = process.platform;
  const arch = process.arch;

  if (platform === "win32") return "downtik-Windows.exe";
  if (platform === "darwin") return arch === "arm64" ? "downtik-mac-arm64" : "downtik-mac-x64";
  if (platform === "linux") return "downtik-Linux";
  return null;
}

function downloadBinary() {
  const binaryName = getPlatformBinary();
  if (!binaryName) {
    console.error(`[downtik] Platform tidak didukung: ${process.platform} ${process.arch}`);
    process.exit(1);
  }

  const url = `https://github.com/${GITHUB_REPO}/releases/download/v${PKG_VERSION}/${binaryName}`;
  const dest = DEST;
  const destDir = path.dirname(dest);

  if (!fs.existsSync(destDir)) {
    fs.mkdirSync(destDir, { recursive: true });
  }

  // Cek apakah binary sudah ada
  if (fs.existsSync(dest)) {
    console.log(`[downtik] Binary sudah ada: ${dest}`);
    return;
  }

  console.log(`[downtik] Mendownload binary untuk ${process.platform}...`);
  console.log(`[downtik] URL: ${url}`);

  const file = fs.createWriteStream(dest);
  https.get(url, (response) => {
    if (response.statusCode !== 200) {
      console.error(`[downtik] Gagal download (HTTP ${response.statusCode})`);
      console.error(`[downtik] Pastikan binary sudah diupload ke GitHub Releases`);
      file.close();
      fs.unlinkSync(dest);
      process.exit(1);
    }
    response.pipe(file);
    file.on("finish", () => {
      file.close();
      // Set executable permission untuk Mac/Linux
      if (process.platform !== "win32") {
        try {
          fs.chmodSync(dest, "755");
        } catch (e) {
          // ignore
        }
      }
      console.log(`[downtik] Binary terinstall: ${dest}`);
    });
  }).on("error", (err) => {
    console.error(`[downtik] Error download: ${err.message}`);
    file.close();
    fs.unlinkSync(dest);
    process.exit(1);
  });
}

// Jika binary sudah include di package (pre-built), skip download
if (fs.existsSync(DEST)) {
  console.log(`[downtik] Binary siap: ${DEST}`);
} else {
  downloadBinary();
}
