from setuptools import setup, find_packages

setup(
    name="logicprobe",
    version="1.0.0",
    author="baba01hacker",
    description="Business logic flaw detector via state machine modeling of multi-step flows",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    url="https://github.com/Baba01hacker666/logicprobe",
    packages=find_packages(),
    install_requires=[
        "requests",
    ],
    entry_points={
        "console_scripts": [
            "logicprobe=logicprobe.main:main",
        ],
    },
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires='>=3.6',
)
