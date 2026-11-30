from unittest.mock import patch

import boto3
import pytest


_aws_patches = []


@pytest.hookimpl(tryfirst=True)
def pytest_sessionstart(session):
    _aws_patches.extend([
        patch.object(boto3, 'client'),
        patch.object(boto3, 'resource'),
    ])
    for aws_patch in _aws_patches:
        aws_patch.start()


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session, exitstatus):
    for aws_patch in reversed(_aws_patches):
        aws_patch.stop()
