"""Shared JavaScript harness for browser runners."""

HARNESS_JS = """
async ([wasmB64, exportName, args, returnType]) => {
    const bytes = Uint8Array.from(atob(wasmB64), c => c.charCodeAt(0));
    try {
        const mod = await WebAssembly.compile(bytes);
        const instance = await WebAssembly.instantiate(mod);
        const exports = instance.exports;

        if (!exports[exportName]) {
            return { stdout: "", function_return: null, stderr: "Missing export: " + exportName, status: "validation_error" };
        }

        try {
            const numericArgs = (args || []).map(a => {
                const n = Number(a);
                return isNaN(n) ? a : n;
            });
            const result = exports[exportName](...numericArgs);

            const toHex = (n, width) => {
                const s = n.toString(16);
                return "0".repeat(Math.max(0, width - s.length)) + s;
            };

            let fn_return;
            if (result === undefined || result === null) {
                fn_return = null;
            } else if (typeof result === "bigint") {
                const mask = (1n << 64n) - 1n;
                const u = result < 0n ? result + (1n << 64n) : result & mask;
                fn_return = "i64:0x" + toHex(u, 16);
            } else if (typeof result === "number") {
                if (returnType === "f32") {
                    const f32 = Math.fround(result);
                    const buf = new ArrayBuffer(4);
                    new Float32Array(buf)[0] = f32;
                    const bits = new Uint32Array(buf)[0];
                    fn_return = "f32:0x" + toHex(bits, 8);
                } else if (returnType === "i32") {
                    fn_return = String(result | 0);
                } else {
                    const buf = new ArrayBuffer(8);
                    new Float64Array(buf)[0] = result;
                    const dv = new DataView(buf);
                    const hi = dv.getUint32(4, true);
                    const lo = dv.getUint32(0, true);
                    fn_return = "f64:0x" + toHex(hi, 8) + toHex(lo, 8);
                }
            } else {
                fn_return = String(result);
            }
            return { stdout: "", function_return: fn_return, stderr: "", status: "ok" };
        } catch (e) {
            const msg = String(e);
            const isHarnessSetupError =
                /is not a function/i.test(msg) ||
                /type incompatibility/i.test(msg) ||
                /too (few|many) parameters/i.test(msg) ||
                /not enough arguments/i.test(msg) ||
                /argument .*required/i.test(msg);
            return {
                stdout: "",
                function_return: null,
                stderr: msg,
                status: isHarnessSetupError ? "validation_error" : "trap"
            };
        }
    } catch (e) {
        const msg = String(e);
        const isValidation = /invalid|malformed|unexpected|type error|compile/i.test(msg);
        return { stdout: "", function_return: null, stderr: msg, status: isValidation ? "validation_error" : "error" };
    }
}
"""
