# concurrency_utils.py
from concurrent.futures import ThreadPoolExecutor, as_completed

from com.sun.shensuan.stock.config.logger import logger


class TaskRunner:
    """通用并发任务执行器"""

    @staticmethod
    def run(tasks, func, max_workers=10, task_name="任务", **kwargs):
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

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # 提交所有任务
            future_to_task = {executor.submit(func, task, **kwargs): task for task in tasks}

            completed = 0
            for future in as_completed(future_to_task):
                try:
                    result = future.result()
                    if result is not None:
                        results.append(result)
                except Exception as e:
                    task = future_to_task[future]
                    logger.error(f"❌ 任务执行异常: {task}, 错误: {e}")

                completed += 1
                if completed % 100 == 0 or completed == total:
                    logger.info(f"📊 [{task_name}] 进度: {completed}/{total} ({completed / total * 100:.1f}%)")

        logger.info(f"✅ [{task_name}] 执行完毕，成功获取 {len(results)} 条数据")
        return results