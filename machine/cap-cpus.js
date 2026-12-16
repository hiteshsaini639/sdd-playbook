// Preloaded by playbook/machine/capped --cpus N: Node sees N CPUs, so a tool
// that sizes its workers by cores (Jest with no --maxWorkers) starts N-1.
const os = require('os');
const cpus = os.cpus;
const n = Number(process.env.CAP_CPUS) || 5;
os.cpus = () => cpus().slice(0, n);
if (os.availableParallelism) os.availableParallelism = () => n;
