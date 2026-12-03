import json, os, time
os.environ['HF_HOME'] = '/home/kwakmw12/.iris-light/training/huggingface'
os.environ['CC'] = '/home/kwakmw12/.iris-light/training/build-tools/bin/cc'
os.environ['CXX'] = os.environ['CC']
import unsloth
import torch, triton, triton.language as tl
import bitsandbytes as bnb

@triton.jit
def add_kernel(X, Y, N: tl.constexpr, BLOCK: tl.constexpr):
    i = tl.program_id(0) * BLOCK + tl.arange(0, BLOCK)
    tl.store(Y + i, tl.load(X + i, i < N, 0) + 1, i < N)

x = torch.randn(256, device='cuda')
y = torch.empty_like(x)
add_kernel[(1,)](x, y, 256, 256)
torch.testing.assert_close(y, x + 1)
layer = bnb.nn.Linear4bit(128,64,bias=False,quant_type='nf4',compute_dtype=torch.bfloat16).cuda()
inp = torch.randn(2,128,device='cuda',dtype=torch.bfloat16,requires_grad=True)
layer(inp).float().square().mean().backward()
assert torch.isfinite(inp.grad).all()
torch.cuda.synchronize()
print(json.dumps({'triton':'PASS','nf4_forward_backward':'PASS','torch':torch.__version__,'triton_version':triton.__version__,'gpu':torch.cuda.get_device_name(),'max_allocated':torch.cuda.max_memory_allocated(),'max_reserved':torch.cuda.max_memory_reserved()}))
