import asyncio
import warnings

from com.sun.shensuan.config import config
from com.sun.shensuan.stock.config.logger import logger
from com.sun.shensuan.stock.v2.data import base, daily
from com.sun.shensuan.stock.v2.data.transform import base as t_base


# 忽略所有 FutureWarning
warnings.simplefilter(action='ignore', category=FutureWarning)

# 用一个全局集合保存任务引用，防止被垃圾回收
background_tasks = set()

def _create_task(coro, task_name="未命名任务"):

    print(f"⏳ 等待 {task_name} 后台任务完成...")
    """发射后不管，但保证任务不会被垃圾回收"""
    task = asyncio.create_task(coro, name=task_name)
    background_tasks.add(task)

    def _on_done(t):
        # 1. 任务完成后，自动从集合中移除，释放内存
        background_tasks.discard(t)

        # 2. 检查任务是否抛出了异常
        if t.cancelled():
            logger.warning(f"⚠️ 后台任务 [{task_name}] 被取消")
        elif t.exception():
            # 这里会捕获并打印任务内部未处理的异常
            logger.error(f"❌ 后台任务 [{task_name}] 执行失败: {t.exception()}")
        else:
            logger.info(f"✅ 后台任务 [{task_name}] 执行成功")

    # 绑定完成回调
    task.add_done_callback(_on_done)
    return task

async def main():

    # step 1
    # 基础数据
    if config.get('data.stock.run.base'):
        # 获取 基础数据
        await base.get()

        # 获取 个股信息（不会阻塞主流程，也不需要等待它们完成）长任务加入后台任务集合
        _create_task(base.get_base_info(), '获取 个股信息')

        # 转换 基础数据 (短任务不加入后台任务集合)
        asyncio.create_task(t_base.run())

    # 【关键修复】在 main 函数结束前，等待所有后台任务执行完毕
    # 这样既能实现主流程不阻塞，又能保证程序退出前后台任务能跑完
    if background_tasks:
        print(f"⏳ 主程序准备退出，等待 {len(background_tasks)} 个后台任务完成...")
        await asyncio.gather(*background_tasks)

    # step 2
    # 日线数据
    if config.get('data.stock.run.daily'):
        # 获取 日线数据(历史行情数据)
        await daily.get()
        # asyncio.create_task(daily.get())  # 多线程退出


if __name__ == '__main__':
    asyncio.run(main())