"""Where the agent's commands run.

All file access goes through the sandbox too, so a symlink made by the agent
cannot trick the host process into reading or writing outside it.
"""
import os
import subprocess
import uuid


class DockerSandbox:
    def __init__(self, workdir, image="python:3.12-slim"):
        self.name = f"agentbench-{uuid.uuid4().hex[:10]}"
        user = f"{os.getuid()}:{os.getgid()}" if hasattr(os, "getuid") else "1000:1000"
        subprocess.run(
            ["docker", "run", "-d", "--rm", "--name", self.name,
             "--network", "none", "--memory", "256m", "--cpus", "1",
             "--pids-limit", "128", "--cap-drop", "ALL",
             "--security-opt", "no-new-privileges", "--read-only",
             "--tmpfs", "/tmp:size=32m", "--user", user,
             "-e", "PYTHONDONTWRITEBYTECODE=1",
             "-v", f"{os.path.abspath(workdir)}:/work", "-w", "/work",
             image, "sleep", "600"],
            check=True, capture_output=True)

    def run(self, command, stdin=None, timeout=20):
        args = ["docker", "exec", "-i", self.name,
                "timeout", str(timeout), "sh", "-c", command]
        return _execute(args, stdin, timeout + 10)

    def close(self):
        subprocess.run(["docker", "rm", "-f", self.name], capture_output=True)


class LocalSandbox:
    """NOT a sandbox. For testing the harness with trusted, scripted actions only."""

    def __init__(self, workdir):
        self.workdir = workdir

    def run(self, command, stdin=None, timeout=20):
        env = {"PATH": os.environ["PATH"], "PYTHONDONTWRITEBYTECODE": "1"}
        return _execute(["sh", "-c", command], stdin, timeout, self.workdir, env)

    def close(self):
        pass


def _execute(args, stdin, timeout, cwd=None, env=None):
    try:
        done = subprocess.run(args, input=stdin or "", capture_output=True, text=True,
                              errors="replace", timeout=timeout, cwd=cwd, env=env)
    except subprocess.TimeoutExpired:
        return 124, "command timed out"
    return done.returncode, done.stdout + done.stderr
