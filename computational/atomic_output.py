"""Publish a staged directory into an exclusively reserved destination."""
import os


def publish_directory(staged, target):
    target.mkdir()
    try:
        os.replace(staged, target)
    except OSError:
        target.rmdir()
        raise
