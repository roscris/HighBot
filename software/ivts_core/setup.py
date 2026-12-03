from glob import glob
from setuptools import setup

package_name = 'ivts_core'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/ivts_core']),
        ('share/ivts_core', ['package.xml']),
        ('share/ivts_core/launch', ['ivts_core/ivts_launch.py']),
        ('share/ivts_core/web', ['index.html']),
        ('share/ivts_core/config', glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=False,
    author='Jianbo Sun, Wentong Wang, Chengyun Zhang, Kangnan Cao, Jinlin Wang, Jisong Mo, Manjun Zhang, Yaling Wu, Hongliang Duan',
    author_email='p2522943@mpu.edu.mo',
    maintainer='Hongliang Duan',
    maintainer_email='hduan@mpu.edu.mo',
    url='https://github.com/roscris/HighBot',
    description='HighBot vision-guided closed-loop control and programmable reagent dispensing',
    license='MIT',
    entry_points={
        'console_scripts': [
            f'{node} = ivts_core.{node}:main'
            for node in [
                'camera_node',
                'image_processor',
                'pump_driver',
                'conveyor_driver',
                'coordinator',
            ]
        ]
    },
)
