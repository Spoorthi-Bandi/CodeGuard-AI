
import subprocess
import uuid
from pathlib import Path


IMAGE_NAME = "ci-cd-test-runner"
TEST_TIMEOUT = 120


def run_tests_in_docker(project_path):

    project_path = Path(project_path).resolve()

    if not project_path.is_dir():
        raise NotADirectoryError(project_path)

    if not (project_path / "tests").is_dir():
        raise FileNotFoundError("Tests directory not found.")

    container_name = f"test-runner-{uuid.uuid4().hex[:12]}"

    command = [
        "docker",
        "run",
        "--name", container_name,
        "--rm",
        "--network", "none",
        "--memory", "512m",
        "--cpus", "1",
        "--pids-limit", "64",
        "--read-only",
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--user", "10001:10001",
        "-e", "PYTHONDONTWRITEBYTECODE=1",
        "-e", "PYTHONUNBUFFERED=1",
        "-e", "HOME=/tmp",
        "--mount",
        f"type=bind,source={project_path},target=/workspace,readonly",
        "--workdir", "/workspace",
        IMAGE_NAME,
        "python",
        "-m",
        "unittest",
        "discover",
        "-s",
        "tests",
        "-v"
    ]

    try:

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=TEST_TIMEOUT
        )

        logs = result.stdout + result.stderr

        return {
            "status": (
                "PASSED" if result.returncode == 0 else "FAILED"
            ),
            "exit_code": result.returncode,
            "logs": logs
        }

    except subprocess.TimeoutExpired:

        subprocess.run(
            ["docker", "rm", "-f", container_name],
            capture_output=True,
            text=True,
            timeout=15
        )

        return {
            "status": "TIMEOUT",
            "exit_code": None,
            "logs": "Test execution exceeded the 120-second limit."
        }

    except FileNotFoundError as error:

        raise RuntimeError(
            "Docker CLI was not found. Check Docker installation and PATH."
        ) from error
