// Vitest falla si la carpeta se abrió como "c:\" en vez de "C:\" (VS Code lo hace en Windows).
// Por eso se ejecuta en un proceso aparte, con la ruta real.
import { spawnSync } from 'node:child_process'
import { realpathSync } from 'node:fs'

const { status } = spawnSync(process.execPath, ['node_modules/vitest/vitest.mjs', 'run', ...process.argv.slice(2)], {
  cwd: realpathSync.native(process.cwd()),
  stdio: 'inherit',
})
process.exit(status ?? 1)
