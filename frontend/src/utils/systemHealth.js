/** Analyze live metrics and return health level + human-readable warning reasons. */

export function analyzeSystemHealth(m) {
  if (!m) return { level: "ok", label: "Healthy", issues: [], summary: "All metrics normal." };

  const issues = [];

  const add = (severity, message, detail, fix) => {
    issues.push({ severity, message, detail, fix });
  };

  // CPU
  if (m.cpu.percent > 90) {
    add("critical", "CPU usage critical", `${m.cpu.percent}% used (limit: 90%)`, "Close heavy apps or check top CPU processes.");
  } else if (m.cpu.percent > 75) {
    add("warn", "CPU usage high", `${m.cpu.percent}% used (warning above 75%)`, "Monitor running processes — CPU load is elevated.");
  }

  // Load average
  const cores = m.cpu.cores_logical || 1;
  if (m.cpu.load_1m > cores * 1.5) {
    add("critical", "System load very high", `Load ${m.cpu.load_1m} on ${cores} cores`, "Too many tasks waiting — reduce background jobs.");
  } else if (m.cpu.load_1m > cores) {
    add("warn", "Load above CPU core count", `Load 1m = ${m.cpu.load_1m}, cores = ${cores}`, "System is overloaded — processes are queuing for CPU time.");
  }

  // Memory
  if (m.memory.percent > 90) {
    add("critical", "RAM almost full", `${m.memory.percent}% used — ${m.memory.used_gb}/${m.memory.total_gb} GB`, "Free memory immediately or add more RAM.");
  } else if (m.memory.percent > 80) {
    add("warn", "RAM usage high", `${m.memory.percent}% used — ${m.memory.used_gb}/${m.memory.total_gb} GB`, "Available RAM is low — close unused applications.");
  }

  // Swap
  if (m.memory.swap_percent > 90) {
    add("critical", "Swap nearly exhausted", `${m.memory.swap_percent}% swap used`, "System is swapping heavily — performance will degrade.");
  } else if (m.memory.swap_percent > 50) {
    add("warn", "High swap usage", `${m.memory.swap_percent}% swap used (${m.memory.swap_used_gb} GB)`, "RAM is insufficient — system is using disk as memory (slow).");
  }

  // Disk root
  if (m.disk.root_percent > 95) {
    add("critical", "Root disk almost full", `${m.disk.root_percent}% on / (${m.disk.root_used_gb}/${m.disk.root_total_gb} GB)`, "Delete old files or expand disk — system may crash.");
  } else if (m.disk.root_percent > 85) {
    add("warn", "Root disk space low", `${m.disk.root_percent}% on / (${m.disk.root_used_gb}/${m.disk.root_total_gb} GB)`, "Free up disk space on root partition.");
  }

  // Other partitions
  for (const p of m.disk.partitions || []) {
    if (p.mountpoint === "/") continue;
    if (p.percent > 95) {
      add("critical", `Partition ${p.mountpoint} full`, `${p.percent}% used (${p.used_gb}/${p.total_gb} GB)`, `Clear space on ${p.mountpoint}.`);
    } else if (p.percent > 90) {
      add("warn", `Partition ${p.mountpoint} almost full`, `${p.percent}% used`, `Monitor storage on ${p.mountpoint}.`);
    }
  }

  // I/O wait
  const iowait = m.cpu.times?.iowait ?? 0;
  if (iowait > 15) {
    add("critical", "Disk I/O bottleneck", `I/O wait ${iowait}%`, "Disk is slow — check disk health or heavy read/write apps.");
  } else if (iowait > 10) {
    add("warn", "Disk I/O wait elevated", `I/O wait ${iowait}% (warning above 10%)`, "CPU waiting for disk — may indicate slow storage.");
  }

  // Temperature
  for (const t of m.sensors?.temperatures || []) {
    if (t.celsius > 85) {
      add("critical", `Overheating: ${t.label}`, `${t.celsius}°C`, "Check cooling / fan — thermal throttling possible.");
    } else if (t.celsius > 70) {
      add("warn", `Temperature high: ${t.label}`, `${t.celsius}°C`, "Monitor hardware temperature.");
    }
  }

  // Network errors
  const netErr = (m.network.io.errors_in ?? 0) + (m.network.io.errors_out ?? 0);
  if (netErr > 100) {
    add("warn", "Network errors detected", `${netErr} total errors`, "Check network cable, driver, or interface issues.");
  }

  const hasCritical = issues.some((i) => i.severity === "critical");
  const level = hasCritical ? "critical" : issues.length ? "warn" : "ok";
  const label = level === "critical" ? "Critical" : level === "warn" ? "Warning" : "Healthy";
  const summary = issues.length
    ? `${issues.length} issue${issues.length > 1 ? "s" : ""} detected: ${issues.map((i) => i.message).join(", ")}`
    : "All metrics within normal limits.";

  return { level, label, issues, summary };
}
