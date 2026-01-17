const express = require('express');
const http = require('http');
const app = express();
const port = 3000;

// Enable JSON body parsing for POST requests
app.use(express.json());

// --- Helper: Make internal HTTP request to self ---
function callSelf(path, method = 'GET') {
    return new Promise((resolve, reject) => {
        const options = {
            hostname: 'localhost',
            port: port,
            path: path,
            method: method,
            headers: { 'Content-Type': 'application/json' }
        };

        const req = http.request(options, (res) => {
            let data = '';
            res.on('data', chunk => data += chunk);
            res.on('end', () => resolve({ status: res.statusCode, body: data }));
        });

        req.on('error', reject);
        if (method === 'POST') req.write('{}');
        req.end();
    });
}

// --- Automatic Trace Generator ---
async function generateTraces() {
    console.log('[TraceGen] Generating traces...');

    try {
        // Call health check
        await callSelf('/');

        // Call fibonacci with random values
        const fibN = Math.floor(Math.random() * 15) + 5; // Random 5-19
        await callSelf(`/fibonacci/${fibN}`);

        // Call checkout
        await callSelf('/checkout', 'POST');

        console.log('[TraceGen] Trace generation cycle complete');
    } catch (err) {
        console.error('[TraceGen] Error:', err.message);
    }
}

// 1. Simple Health Check
app.get('/', (req, res) => {
    console.log("Health check endpoint called");
    res.json({ status: 'ok', timestamp: new Date().toISOString() });
});

// 2. Fibonacci (CPU intensive) - FIXED: Use iterative approach for large n
app.get('/fibonacci/:n', (req, res) => {
    const n = parseInt(req.params.n);
    if (isNaN(n) || n < 0) {
        return res.status(400).json({ error: "n must be a non-negative integer" });
    }

    // Cap n to prevent stack overflow (recursive is slow for n > 40)
    if (n > 40) {
        return res.status(400).json({ error: "n must be <= 40 to prevent timeout" });
    }

    // Iterative implementation (efficient)
    let a = 0, b = 1;
    for (let i = 0; i < n; i++) {
        [a, b] = [b, a + b];
    }

    console.log(`Calculated Fibonacci(${n}) = ${a}`);
    res.json({ n, result: a });
});

// 3. Checkout Simulation - FIXED: Wrapped in promise for proper async handling
app.post('/checkout', async (req, res) => {
    console.log("Starting checkout process");

    try {
        // Step 1: DB Query
        await new Promise(resolve => setTimeout(resolve, 100));
        console.log("DB Query executed");

        // Step 2: Payment Gateway (20% failure rate)
        await new Promise(resolve => setTimeout(resolve, 300));
        if (Math.random() < 0.2) {
            console.error("Payment Gateway Failed");
            return res.status(502).json({ error: "Payment Gateway Failed" });
        }
        console.log("Payment processed");

        // Step 3: Inventory Update
        await new Promise(resolve => setTimeout(resolve, 100));
        console.log("Inventory updated");

        console.log("Checkout successful");
        res.json({ status: "success", orderId: Math.floor(Math.random() * 90000) + 10000 });
    } catch (err) {
        console.error("Checkout error:", err);
        res.status(500).json({ error: "Internal server error" });
    }
});

// 4. Manual trigger for trace generation
app.get('/generate-traces', async (req, res) => {
    await generateTraces();
    res.json({ status: 'Traces generated' });
});

// Start server and trace generator
app.listen(port, () => {
    console.log(`App listening on port ${port}`);

    // Start automatic trace generation every 30 seconds
    setInterval(generateTraces, 30000);

    // Generate initial traces after 5 seconds (let server warm up)
    setTimeout(generateTraces, 5000);
});
