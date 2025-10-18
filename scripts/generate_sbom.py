#!/usr/bin/env python3
"""
SBOM (Software Bill of Materials) Generation Script for Trusted News Service

This script generates a Software Bill of Materials in CycloneDX format
for dependency tracking and security analysis.
"""

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List
import pkg_resources


class SBOMGenerator:
    """Generates SBOM in CycloneDX format for Python projects."""

    def __init__(self, project_root: str = None):
        self.project_root = (
            Path(project_root) if project_root else Path(__file__).parent.parent
        )
        self.sbom = {
            "bomFormat": "CycloneDX",
            "specVersion": "1.4",
            "serialNumber": f"urn:uuid:{self._generate_uuid()}",
            "version": 1,
            "metadata": {},
            "components": [],
        }

    def _generate_uuid(self) -> str:
        """Generate a simple UUID for the SBOM serial number."""
        import uuid

        return str(uuid.uuid4())

    def analyze_dependencies(self) -> List[Dict[str, Any]]:
        """Analyze project dependencies from requirements files and installed packages."""
        components = []

        # Read requirements.txt
        requirements_file = self.project_root / "requirements.txt"
        if requirements_file.exists():
            with open(requirements_file, "r") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#"):
                        component = self._parse_requirement_line(line)
                        if component:
                            components.append(component)

        # Read pyproject.toml dependencies
        pyproject_file = self.project_root / "pyproject.toml"
        if pyproject_file.exists():
            try:
                import tomllib

                with open(pyproject_file, "rb") as f:
                    pyproject_data = tomllib.load(f)

                deps = []
                if "tool" in pyproject_data and "poetry" in pyproject_data["tool"]:
                    # Poetry format
                    poetry_deps = pyproject_data["tool"]["poetry"].get(
                        "dependencies", {}
                    )
                    deps.extend(poetry_deps.keys())
                elif "project" in pyproject_data:
                    # PEP 621 format
                    project_deps = pyproject_data["project"].get("dependencies", [])
                    deps.extend(project_deps)

                for dep in deps:
                    component = self._parse_requirement_line(dep)
                    if component:
                        components.append(component)

            except ImportError:
                print("Warning: tomllib not available for pyproject.toml parsing")
            except Exception as e:
                print(f"Warning: Could not parse pyproject.toml: {e}")

        # Get installed package versions
        try:
            installed_packages = {
                pkg.key: pkg.version for pkg in pkg_resources.working_set
            }
            for component in components:
                pkg_name = component["name"].lower().replace("-", "").replace("_", "")
                if pkg_name in installed_packages:
                    component["version"] = installed_packages[pkg_name]
        except Exception as e:
            print(f"Warning: Could not get installed package versions: {e}")

        return components

    def _parse_requirement_line(self, line: str) -> Dict[str, Any]:
        """Parse a requirement line into component format."""
        # Remove comments and extra whitespace
        line = line.split("#")[0].strip()
        if not line:
            return None

        # Parse package name and version specifiers
        # Handle formats like: package==1.0.0, package>=1.0.0, package[extras]>=1.0.0
        match = re.match(r"^([a-zA-Z0-9][a-zA-Z0-9._-]*[a-zA-Z0-9]|[a-zA-Z0-9])", line)
        if not match:
            return None

        package_name = match.group(1)

        # Extract version constraint
        version_constraint = ""
        if ">=" in line:
            version_constraint = line.split(">=")[1].strip()
        elif "==" in line:
            version_constraint = line.split("==")[1].strip()
        elif ">" in line:
            version_constraint = line.split(">")[1].strip()

        component = {
            "type": "library",
            "name": package_name,
            "version": version_constraint or "latest",
            "purl": f"pkg:pypi/{package_name}@{version_constraint or 'latest'}",
            "properties": [{"name": "dependency_type", "value": "direct"}],
        }

        return component

    def generate_metadata(self) -> Dict[str, Any]:
        """Generate SBOM metadata."""
        metadata = {
            "timestamp": datetime.now().isoformat(),
            "tools": [
                {
                    "vendor": "Trusted News Service",
                    "name": "SBOM Generator",
                    "version": "1.0.0",
                }
            ],
            "component": {
                "type": "application",
                "name": "Trusted News Service",
                "version": "1.0.0",
                "description": "Production-grade news intelligence platform with trust analysis",
            },
        }
        return metadata

    def generate_sbom(self) -> Dict[str, Any]:
        """Generate the complete SBOM."""
        self.sbom["metadata"] = self.generate_metadata()
        self.sbom["components"] = self.analyze_dependencies()

        return self.sbom

    def save_sbom(self, output_path: str = "docs/sbom.json", format: str = "cyclonedx"):
        """Save the SBOM to a file."""
        sbom = self.generate_sbom()

        output_file = self.project_root / output_path
        output_file.parent.mkdir(parents=True, exist_ok=True)

        if format.lower() == "cyclonedx":
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(sbom, f, indent=2, ensure_ascii=False)
        else:
            # For other formats, could implement SPDX or other standards
            print(f"Warning: Format '{format}' not implemented, using CycloneDX")

        print(f"SBOM saved to {output_file}")
        return str(output_file)


def main():
    """Main entry point for SBOM generation."""
    generator = SBOMGenerator()
    output_path = generator.save_sbom()

    print("SBOM generation completed!")
    print(f"Output: {output_path}")

    # Print summary
    sbom = generator.generate_sbom()
    components = sbom.get("components", [])
    print(f"\nDependencies found: {len(components)}")

    # Count by type
    direct_deps = sum(
        1
        for c in components
        if any(
            p.get("name") == "dependency_type" and p.get("value") == "direct"
            for p in c.get("properties", [])
        )
    )
    print(f"- Direct dependencies: {direct_deps}")


if __name__ == "__main__":
    main()
