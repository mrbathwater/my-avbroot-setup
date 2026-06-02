# SPDX-License-Identifier: GPL-3.0-only

from collections.abc import Iterable
import logging
from pathlib import Path
from typing import override
import zipfile

from lib import modules
from lib.filesystem import CpioFs, ExtFs
from lib.modules import Module, ModuleRequirements


logger = logging.getLogger(__name__)


class HailModule(Module):
    def __init__(self, zip: Path, sig: Path) -> None:
        super().__init__()

        # Hail is built from our own fork in CI and is not signed with
        # chenxiaolong's key, so signature verification is intentionally
        # skipped. The `sig` argument is accepted for interface compatibility
        # with patch.py and is unused.
        self.zip: Path = zip

    @override
    def requirements(self) -> ModuleRequirements:
        return ModuleRequirements(
            boot_images=set(),
            ext_images={'system'},
            selinux_patching=False,
        )

    @override
    def inject(
        self,
        boot_fs: dict[str, CpioFs],
        ext_fs: dict[str, ExtFs],
        sepolicies: Iterable[Path],
    ) -> None:
        logger.info(f'Injecting Hail: {self.zip}')

        system_fs = ext_fs['system']

        with zipfile.ZipFile(self.zip, 'r') as z:
            for path in z.namelist():
                if path.endswith('/'):
                    continue
                if not (path.endswith('.apk') or path.endswith('.xml')):
                    continue
                modules.zip_extract(z, path, system_fs)
