# Integration hook for PolicyGate and SandboxExecutor
def attach_hydra_to_executor(executor):
    executor.hydra_enabled = True
