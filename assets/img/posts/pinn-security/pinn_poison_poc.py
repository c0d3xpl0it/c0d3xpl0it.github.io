# Physics parameter poisoning: a minimal, self-contained PINN demo.
# Solves the 1D heat equation u_t = alpha * u_xx on x in [0,1], t in [0,1]
# with u(x,0) = sin(pi x) and u(0,t) = u(1,t) = 0.
# Trains once with the true diffusivity and once with a poisoned one,
# then compares training loss with the error against the TRUE physics.
import math
import torch

torch.manual_seed(0)
PI = math.pi
ALPHA_TRUE = 0.10


def exact(x, t, alpha):
    return torch.sin(PI * x) * torch.exp(-alpha * PI**2 * t)


def train_pinn(alpha, steps=4000):
    net = torch.nn.Sequential(
        torch.nn.Linear(2, 32), torch.nn.Tanh(),
        torch.nn.Linear(32, 32), torch.nn.Tanh(),
        torch.nn.Linear(32, 32), torch.nn.Tanh(),
        torch.nn.Linear(32, 1))
    opt = torch.optim.Adam(net.parameters(), lr=1e-3)
    for _ in range(steps):
        # Collocation points inside the domain
        x = torch.rand(1000, 1, requires_grad=True)
        t = torch.rand(1000, 1, requires_grad=True)
        u = net(torch.cat([x, t], 1))
        u_t = torch.autograd.grad(u.sum(), t, create_graph=True)[0]
        u_x = torch.autograd.grad(u.sum(), x, create_graph=True)[0]
        u_xx = torch.autograd.grad(u_x.sum(), x, create_graph=True)[0]
        loss_pde = ((u_t - alpha * u_xx) ** 2).mean()
        # Initial condition at t = 0
        x0 = torch.rand(200, 1)
        loss_ic = ((net(torch.cat([x0, torch.zeros_like(x0)], 1))
                    - torch.sin(PI * x0)) ** 2).mean()
        # Boundary conditions at x = 0 and x = 1
        tb = torch.rand(200, 1)
        xb = torch.randint(0, 2, (200, 1)).float()
        loss_bc = (net(torch.cat([xb, tb], 1)) ** 2).mean()
        loss = loss_pde + loss_ic + loss_bc
        opt.zero_grad()
        loss.backward()
        opt.step()
    return net, loss.item()


def rel_l2(net, alpha_ref):
    g = torch.linspace(0, 1, 101)
    x, t = torch.meshgrid(g, g, indexing="ij")
    with torch.no_grad():
        pred = net(torch.stack([x.flatten(), t.flatten()], 1)).view(101, 101)
    ref = exact(x, t, alpha_ref)
    return (torch.norm(pred - ref) / torch.norm(ref)).item()


for label, alpha in [("clean   ", ALPHA_TRUE), ("poisoned", 0.03)]:
    net, loss = train_pinn(alpha)
    print(f"{label} alpha={alpha:.2f}  training loss={loss:.1e}  "
          f"error vs true physics={100 * rel_l2(net, ALPHA_TRUE):.1f}%")
