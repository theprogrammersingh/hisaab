# Puts fine-tuned FunctionGemma weights into onnx-community's browser graph (q4f16) for Transformers.js.
# Concept: reuse a graph that already runs on WebGPU and change only its numbers, so nothing else can break.
#
#   python to_onnx.py WEIGHTS_DIR GRAPH OUT_FILE      (weights: a folder with model.safetensors)
#   python to_onnx.py --check BASE_WEIGHTS_DIR GRAPH  (base weights must rebuild the original graph)
import json
import re
import struct
import sys
from pathlib import Path

import numpy as np
import onnx
from onnx import numpy_helper
from onnxruntime.capi._pybind_state import quantize_matmul_4bits

BLOCK = 32  # matches the graph's MatMulNBits nodes: 4 bits, block size 32, symmetric (no zero points)


def read_safetensors(path):
    """A tiny reader that also handles bfloat16, which numpy can't load directly."""
    data = Path(path).read_bytes()
    size = struct.unpack('<Q', data[:8])[0]
    header = json.loads(data[8:8 + size])
    tensors = {}
    for name, info in header.items():
        if name == '__metadata__':
            continue
        start, end = info['data_offsets']
        raw = data[8 + size + start:8 + size + end]
        if info['dtype'] == 'BF16':
            array = (np.frombuffer(raw, np.uint16).astype(np.uint32) << 16).view(np.float32)
        else:
            array = np.frombuffer(raw, {'F32': np.float32, 'F16': np.float16}[info['dtype']]).astype(np.float32)
        tensors[name] = array.reshape(info['shape'])
    return tensors


def source(name):
    """The PyTorch weight behind a graph weight, and whether the graph stores it transposed."""
    name = re.sub(r'\.MatMul\.weight(_Q4|_scales)$', '.weight', name)
    if '.final_norm_layernorm.' in name:
        return 'model.norm.weight', False
    name = name.replace('.attn.', '.self_attn.').replace('_norm.layernorm.weight', '_norm.weight')
    return name, name.endswith('_proj.weight')


def quantize(weight_kn):
    """4-bit blocks along K, the same layout and rounding onnxruntime's own quantizer uses."""
    k, n = weight_kn.shape
    blocks = k // BLOCK
    packed = np.zeros((n, blocks, BLOCK // 2), dtype=np.uint8)
    scales = np.zeros(n * blocks, dtype=np.float16)
    zero_points = np.zeros(n * ((blocks + 1) // 2), dtype=np.uint8)
    quantize_matmul_4bits(packed, np.ascontiguousarray(weight_kn, np.float16), scales, zero_points, BLOCK, n, k, True)
    return packed, scales.reshape(n, blocks)


def new_values(graph, weights):
    """Every weight initializer of the graph, rebuilt from `weights`. Constants are left alone."""
    out = {}
    for init in graph.initializer:
        name = init.name
        if name.endswith('_scales'):
            continue  # written together with its _Q4 partner
        if name == 'model.embed_tokens.weight':
            out[name] = weights[name].astype(np.float16)
        elif name.endswith('_Q4'):
            pt_name, _ = source(name)
            packed, scales = quantize(weights[pt_name].T)
            out[name], out[name[:-3] + '_scales'] = packed, scales
        elif name.endswith('layernorm.weight'):
            # Gemma's norms multiply by (1 + weight); the graph stores the sum.
            out[name] = (weights[source(name)[0]] + 1).astype(numpy_helper.to_array(init).dtype)
    return out


def main(args):
    check = args[0] == '--check'
    weights_dir, graph_path = args[1:3] if check else args[:2]
    model = onnx.load(graph_path)  # reads model_q4f16.onnx_data from the same folder
    weights = read_safetensors(Path(weights_dir) / 'model.safetensors')
    values = new_values(model.graph, weights)
    print(f'{len(values)} weights rebuilt out of {len(model.graph.initializer)} initializers')
    if check:
        return compare(model.graph, values)
    for init in model.graph.initializer:
        if init.name in values:
            init.CopyFrom(numpy_helper.from_array(values[init.name], init.name))
    out = Path(args[2])
    out.parent.mkdir(parents=True, exist_ok=True)
    onnx.save(model, out, save_as_external_data=True, all_tensors_to_one_file=True, location=out.name + '_data')
    print(f'Wrote {out} and {out.name}_data')


def compare(graph, values):
    worst = 0.0
    for init in graph.initializer:
        if init.name not in values:
            continue
        old = numpy_helper.to_array(init)
        new = values[init.name]
        assert old.shape == new.shape and old.dtype == new.dtype, (init.name, old.shape, new.shape, old.dtype, new.dtype)
        if old.dtype == np.uint8:
            diff = np.mean(old != new)  # share of packed bytes that differ
        else:
            diff = float(np.max(np.abs(old.astype(np.float32) - new.astype(np.float32))))
        worst = max(worst, diff)
        if diff > 1e-3:
            print(f'  {init.name}: differs by {diff:.4f}')
    print(f'Largest difference: {worst:.6f}' + ('  (match)' if worst <= 1e-3 else ''))


if __name__ == '__main__':
    main(sys.argv[1:])
