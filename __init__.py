from .core import router as core_router
from .bot_mgr import router as bot_mgr_router
from .commands import router as cmd_router
from .buttons import router as btn_router
from .broadcast import router as bc_router
from .stats import router as stats_router
from .templates import router as tpl_router

routers = [core_router, bot_mgr_router, cmd_router, btn_router, bc_router, stats_router, tpl_router]