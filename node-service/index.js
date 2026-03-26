const express = require('express');
const { runFlyaiCommand, validateCli, getPendingCount, getActiveCount, MAX_CONCURRENT } = require('./flyai-bridge');

const app = express();
app.use(express.json());

const PORT = process.env.PORT || 3000;
let cliValid = false;

// Structured JSON logging
function log(level, msg, meta = {}) {
  const entry = {
    ts: new Date().toISOString(),
    level,
    service: 'node-flyai',
    msg,
    ...meta,
  };
  if (meta.request_id) entry.request_id = meta.request_id;
  console.log(JSON.stringify(entry));
}

// Health check
app.get('/health', (req, res) => {
  res.json({
    status: cliValid ? 'ok' : 'degraded',
    cli_valid: cliValid,
    active: getActiveCount(),
    pending: getPendingCount(),
    max_concurrent: MAX_CONCURRENT,
  });
});

// Concurrency guard middleware
function concurrencyGuard(req, res, next) {
  if (getActiveCount() >= MAX_CONCURRENT) {
    log('warn', 'Concurrency limit reached', { request_id: req.headers['x-request-id'] });
    return res.status(429).json({
      success: false,
      error: 'concurrency_limit',
      message: `并发上限 ${MAX_CONCURRENT} 已满，请稍后重试`,
    });
  }
  next();
}

// Route: general search
app.post('/api/search', concurrencyGuard, async (req, res) => {
  const { query, type = 'general' } = req.body;
  const requestId = req.headers['x-request-id'] || '';
  if (!query) return res.status(400).json({ success: false, error: 'missing_query', message: '缺少 query 参数' });

  log('info', 'search', { query, type, request_id: requestId });
  try {
    const result = await runFlyaiCommand('fliggy-fast-search', ['--query', query]);
    res.json({ success: true, data: result.data, duration: result.duration });
  } catch (err) {
    log('error', 'search failed', { query, error: err.error, request_id: requestId });
    res.status(500).json({ success: false, ...err });
  }
});

// Route: flight search
app.post('/api/flight', concurrencyGuard, async (req, res) => {
  const { query, date } = req.body;
  const requestId = req.headers['x-request-id'] || '';
  if (!query) return res.status(400).json({ success: false, error: 'missing_query', message: '缺少 query 参数' });

  log('info', 'flight search', { query, date, request_id: requestId });
  try {
    const args = ['--query', query];
    if (date) args.push('--date', date);
    const result = await runFlyaiCommand('fliggy-flight-search', args);
    res.json({ success: true, data: result.data, duration: result.duration });
  } catch (err) {
    log('error', 'flight search failed', { query, error: err.error, request_id: requestId });
    res.status(500).json({ success: false, ...err });
  }
});

// Route: hotel search
app.post('/api/hotel', concurrencyGuard, async (req, res) => {
  const { query, checkin, checkout } = req.body;
  const requestId = req.headers['x-request-id'] || '';
  if (!query) return res.status(400).json({ success: false, error: 'missing_query', message: '缺少 query 参数' });

  log('info', 'hotel search', { query, checkin, checkout, request_id: requestId });
  try {
    const args = ['--query', query];
    if (checkin) args.push('--checkin', checkin);
    if (checkout) args.push('--checkout', checkout);
    const result = await runFlyaiCommand('fliggy-hotel-search', args);
    res.json({ success: true, data: result.data, duration: result.duration });
  } catch (err) {
    log('error', 'hotel search failed', { query, error: err.error, request_id: requestId });
    res.status(500).json({ success: false, ...err });
  }
});

// Route: POI search
app.post('/api/poi', concurrencyGuard, async (req, res) => {
  const { query } = req.body;
  const requestId = req.headers['x-request-id'] || '';
  if (!query) return res.status(400).json({ success: false, error: 'missing_query', message: '缺少 query 参数' });

  log('info', 'poi search', { query, request_id: requestId });
  try {
    const result = await runFlyaiCommand('fliggy-poi-search', ['--query', query]);
    res.json({ success: true, data: result.data, duration: result.duration });
  } catch (err) {
    log('error', 'poi search failed', { query, error: err.error, request_id: requestId });
    res.status(500).json({ success: false, ...err });
  }
});

// Startup
async function start() {
  try {
    await validateCli();
    cliValid = true;
    log('info', 'FlyAI CLI validated successfully');
  } catch (err) {
    log('error', `FlyAI CLI validation failed: ${err.message}`);
    log('error', 'Service starting in degraded mode — CLI not available');
  }

  app.listen(PORT, () => {
    log('info', `Node.js FlyAI service listening on port ${PORT}`);
  });
}

start();

module.exports = app;
