const express = require('express');
const app = express();
const port = 3000;

// 1. Simple Health Check
app.get('/', (req, res) => {
    console.log("Health check endpoint called");
    res.json({ status: 'ok' });
});

// 2. Fibonacci (CPU intensive)
app.get('/fibonacci/:n', (req, res) => {
    const n = parseInt(req.params.n);
    if (isNaN(n) || n < 0) {
        return res.status(400).json({ error: "n must be a non-negative integer" });
    }

    // Intentionally inefficient recursive implementation to generate work
    const fib = (num) => {
        if (num <= 1) return num;
        return fib(num - 1) + fib(num - 2);
    };

    const result = fib(n);
    console.log(`Calculated Fibonacci(${n}) = ${result}`);
    res.json({ n, result });
});

// 3. Checkout Simulation (Async/IO simulation)
app.post('/checkout', (req, res) => {
    console.log("Starting checkout process");

    // Simulate steps
    setTimeout(() => {
        console.log("DB Query executed");

        setTimeout(() => {
            if (Math.random() < 0.2) {
                console.error("Payment Gateway Failed");
                return res.status(502).json({ error: "Payment Gateway Failed" });
            }
            console.log("Payment processed");

            setTimeout(() => {
                console.log("Inventory updated");
                console.log("Checkout successful");
                res.json({ status: "success", orderId: Math.floor(Math.random() * 90000) + 10000 });
            }, 100);

        }, 300);

    }, 100);
});

app.listen(port, () => {
    console.log(`App listening on port ${port}`);
});
