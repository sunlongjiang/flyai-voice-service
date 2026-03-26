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

// Route: flight search — fallback to fast-search if no origin/destination
app.post('/api/flight', concurrencyGuard, async (req, res) => {
  const { query, origin, destination, date } = req.body;
  const requestId = req.headers['x-request-id'] || '';
  if (!query && !origin) return res.status(400).json({ success: false, error: 'missing_query', message: '缺少 query 或 origin 参数' });

  log('info', 'flight search', { query, origin, destination, date, request_id: requestId });
  try {
    let result;
    if (origin && destination) {
      const args = ['--origin', origin, '--destination', destination];
      if (date) args.push('--dep-date', date);
      result = await runFlyaiCommand('search-flight', args);
    } else {
      result = await runFlyaiCommand('fliggy-fast-search', ['--query', query || `${origin}到${destination}的机票`]);
    }
    res.json({ success: true, data: result.data, duration: result.duration });
  } catch (err) {
    log('error', 'flight search failed', { query, error: err.error, request_id: requestId });
    res.status(500).json({ success: false, ...err });
  }
});

// Route: hotel search — fallback to fast-search if no dest-name
app.post('/api/hotel', concurrencyGuard, async (req, res) => {
  const { query, checkin, checkout } = req.body;
  const requestId = req.headers['x-request-id'] || '';
  if (!query) return res.status(400).json({ success: false, error: 'missing_query', message: '缺少 query 参数' });

  log('info', 'hotel search', { query, checkin, checkout, request_id: requestId });
  try {
    let result;
    if (checkin) {
      const args = ['--dest-name', query, '--check-in-date', checkin];
      if (checkout) args.push('--check-out-date', checkout);
      result = await runFlyaiCommand('search-hotels', args);
    } else {
      result = await runFlyaiCommand('search-hotels', ['--dest-name', query]);
    }
    res.json({ success: true, data: result.data, duration: result.duration });
  } catch (err) {
    log('error', 'hotel search failed', { query, error: err.error, request_id: requestId });
    res.status(500).json({ success: false, ...err });
  }
});

// Route: POI search — fallback to fast-search if no city
app.post('/api/poi', concurrencyGuard, async (req, res) => {
  const { query, city, category } = req.body;
  const requestId = req.headers['x-request-id'] || '';
  if (!query && !city) return res.status(400).json({ success: false, error: 'missing_query', message: '缺少 query 或 city 参数' });

  log('info', 'poi search', { query, city, category, request_id: requestId });
  try {
    let result;
    if (city) {
      const args = ['--city-name', city];
      if (query) args.push('--keyword', query);
      if (category) args.push('--category', category);
      result = await runFlyaiCommand('search-poi', args);
    } else {
      result = await runFlyaiCommand('fliggy-fast-search', ['--query', query]);
    }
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
