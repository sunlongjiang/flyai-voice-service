const { exec, spawn } = require('child_process');
const pLimit = require('p-limit');

const MAX_CONCURRENT = parseInt(process.env.MAX_CONCURRENT || '10', 10);
const SUBPROCESS_TIMEOUT_MS = 10000;
const SIGKILL_GRACE_MS = 2000;

const limit = pLimit(MAX_CONCURRENT);

function runFlyaiCommand(command, args) {
  return limit(() => new Promise((resolve, reject) => {
    const startTime = Date.now();
    const fullCommand = `flyai ${command} ${args.map(a => `'${a}'`).join(' ')}`;

    const child = spawn('flyai', [command, ...args], {
      stdio: ['pipe', 'pipe', 'pipe'],
      timeout: SUBPROCESS_TIMEOUT_MS,
    });

    let stdout = '';
    let stderr = '';
    let killed = false;

    child.stdout.on('data', (data) => { stdout += data.toString(); });
    child.stderr.on('data', (data) => { stderr += data.toString(); });

    const timeout = setTimeout(() => {
      killed = true;
      child.kill('SIGTERM');
      setTimeout(() => {
        if (!child.killed) {
          child.kill('SIGKILL');
        }
      }, SIGKILL_GRACE_MS);
    }, SUBPROCESS_TIMEOUT_MS);

    child.on('close', (code) => {
      clearTimeout(timeout);
      const duration = Date.now() - startTime;

      if (killed) {
        reject({
          error: 'flyai_timeout',
          message: `FlyAI 查询超时 (${SUBPROCESS_TIMEOUT_MS}ms)`,
          duration,
        });
        return;
      }

      if (code !== 0) {
        reject({
          error: 'flyai_error',
          message: stderr || `FlyAI 退出码: ${code}`,
          duration,
        });
        return;
      }

      try {
        const data = JSON.parse(stdout);
        resolve({ data, duration });
      } catch (e) {
        reject({
          error: 'flyai_parse_error',
          message: `FlyAI 返回了无效的 JSON: ${stdout.substring(0, 200)}`,
          duration,
        });
      }
    });

    child.on('error', (err) => {
      clearTimeout(timeout);
      reject({
        error: 'flyai_spawn_error',
        message: err.message,
        duration: Date.now() - startTime,
      });
    });
  }));
}

async function validateCli() {
  return new Promise((resolve, reject) => {
    exec('flyai --help', { timeout: 5000 }, (err, stdout, stderr) => {
      if (err) {
        reject(new Error(`FlyAI CLI 不可用: ${err.message}`));
      } else {
        resolve(true);
      }
    });
  });
}

function getPendingCount() {
  return limit.pendingCount;
}

function getActiveCount() {
  return limit.activeCount;
}

module.exports = { runFlyaiCommand, validateCli, getPendingCount, getActiveCount, MAX_CONCURRENT };
