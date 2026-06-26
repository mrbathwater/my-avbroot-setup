# SPDX-FileCopyrightText: 2024-2025 Andrew Gunnerson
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


class AppManagerModule(Module):
    """Inject App Manager as a privileged system app (rootless OTA only).

    Modeled on HailModule / BCRModule: the module zip is just system-partition
    files (system/priv-app/AppManager/AppManager.apk +
    system/etc/permissions/privapp-permissions-<package>.xml). It is assembled
    locally by the pixeneos build from a prebuilt App Manager APK, so it is NOT
    signed with chenxiaolong's SSH key: signature verification is skipped and the
    ``sig`` argument is optional and ignored. No init script is needed; placement
    in priv-app plus the privapp-permissions allowlist is what makes App Manager
    privileged.
    """

    def __init__(self, zip: Path, sig: Path | None = None) -> None:
        super().__init__()

        # Intentionally no modules.verify_ssh_sig(...) here — see class docstring.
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
        logger.info(f'Injecting App Manager: {self.zip}')

        system_fs = ext_fs['system']
        apk = None

        with zipfile.ZipFile(self.zip, 'r') as z:
            for path in z.namelist():
                if not path.endswith('.apk') and not path.endswith('.xml'):
                    continue
                elif path.endswith('.apk'):
                    apk = path

                modules.zip_extract(z, path, system_fs)

        assert apk, 'App Manager module zip contained no APK'
