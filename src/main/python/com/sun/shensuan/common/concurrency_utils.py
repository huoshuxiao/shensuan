# concurrency_utils.py
import asyncio
from concurrent.futures import ThreadPoolExecutor, as_completed

from com.sun.shensuan.stock.config.logger import logger


class TaskRunner:
    """通用并发任务执行器"""

    # 内存开销极低：相比 ThreadPoolExecutor 创建几十个系统级线程，asyncio 的协程切换开销极小，可以轻松支撑数百个并发任务。
    @staticmethod
    async def run(tasks, func, max_workers=10, task_name="任务", **kwargs):
        """
        并发执行任务

        Args:
            tasks (list): 任务参数列表，每个元素将作为参数传给 func
            func (callable): 单个任务的执行函数，签名为 func(task, **kwargs)
            max_workers (int): 最大并发线程数
            task_name (str): 任务名称（用于日志打印）
            **kwargs: 传递给 func 的额外固定参数

        Returns:
            list: 所有任务成功执行后的返回值列表（过滤掉 None）
        """
        results = []
        total = len(tasks)
        if total == 0:
            return results

        logger.info(f"🚀 开始并发执行 [{task_name}]，共 {total} 个任务，并发数: {max_workers}")

        # 优雅限流：Semaphore 保证了即使有 5000 个任务，同一时刻也最多只有 max_workers 个请求发往雪球服务器。
        # 使用信号量限制同时执行的协程数量，防止压垮目标服务器
        semaphore = asyncio.Semaphore(max_workers)
        completed_count = 0

        async def _safe_wrapper(task):
            """内部包装器：处理信号量、异常捕获和进度打印"""
            nonlocal completed_count
            async with semaphore:
                try:
                    result = await func(task, **kwargs)
                    if result is not None:
                        return result
                except Exception as e:
                    logger.error(f"❌ 异步任务执行异常: {task}, 错误: {e}")
                    return None
                finally:
                    completed_count += 1
                    if completed_count % 100 == 0 or completed_count == total:
                        logger.info(f"📊 [{task_name}] 进度: {completed_count}/{total} ({completed_count / total * 100:.1f}%)")

        # 批量创建任务并并发执行
        coroutines = [_safe_wrapper(task) for task in tasks]
        raw_results = await asyncio.gather(*coroutines)

        # 过滤掉 None 值
        results = [res for res in raw_results if res is not None]

        # with ThreadPoolExecutor(max_workers=max_workers) as executor:
        #     # 提交所有任务
        #     future_to_task = {executor.submit(func, task, **kwargs): task for task in tasks}
        #
        #     completed = 0
        #     for future in as_completed(future_to_task):
        #         try:
        #             result = future.result()
        #             if result is not None:
        #                 results.append(result)
        #         except Exception as e:
        #             task = future_to_task[future]
        #             logger.error(f"❌ 任务执行异常: {task}, 错误: {e}")
        #
        #         completed += 1
        #         if completed % 100 == 0 or completed == total:
        #             logger.info(f"📊 [{task_name}] 进度: {completed}/{total} ({completed / total * 100:.1f}%)")

        logger.info(f"✅ [{task_name}] 执行完毕，成功获取 {len(results)} 条数据")
        return results