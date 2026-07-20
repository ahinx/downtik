const fs = require("fs");
const path = require("path");

// Hapus binary saat uninstall
const binDir = path.join(__dirname, "bin");
const binaryName = process.platform === "win32" ? "downtik.exe" : "downtik";
const binaryPath = path.join(binDir, binaryName);

if (fs.existsSync(binaryPath)) {
  try {
    fs.unlinkSync(binaryPath);
    console.log(`[downtik] Binary dihapus: ${binaryPath}`);
  } catch (e) {
    console.error(`[downtik] Gagal hapus binary: ${e.message}`);
  }
}
