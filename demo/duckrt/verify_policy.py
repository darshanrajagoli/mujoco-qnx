import sys, subprocess, numpy as np, onnxruntime as ort
rng = np.random.default_rng(0); X = rng.normal(0, 1, (5000, 101)).astype(np.float32)
s = ort.InferenceSession(sys.argv[1], providers=["CPUExecutionProvider"])
ref = np.concatenate([s.run(None, {"obs": X[i:i+1]})[0] for i in range(len(X))])
out = np.frombuffer(subprocess.run([sys.argv[2]], input=X.tobytes(), capture_output=True).stdout, np.float32).reshape(ref.shape)
print(f"cases={len(X)} max_abs_err={np.abs(out-ref).max():.3e}")
