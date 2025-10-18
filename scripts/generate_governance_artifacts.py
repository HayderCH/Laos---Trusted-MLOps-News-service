#!/usr/bin/env python3
"""
Governance Artifacts Generator for Trusted News Service

This script generates all governance artifacts required for production deployment:
- DataCard (dataset documentation)
- ModelCard (model documentation)
- SBOM (Software Bill of Materials)
- Governance Report (summary of all artifacts)
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List


class GovernanceGenerator:
    """Generates all governance artifacts for the Trusted News Service."""

    def __init__(self, project_root: str = None):
        self.project_root = (
            Path(project_root) if project_root else Path(__file__).parent.parent
        )
        self.docs_dir = self.project_root / "docs"
        self.docs_dir.mkdir(exist_ok=True)

    def generate_all_artifacts(self) -> Dict[str, Any]:
        """Generate all governance artifacts."""
        print("🏛️ Generating Governance Artifacts for Trusted News Service")
        print("=" * 60)

        artifacts = {}

        # Generate DataCard
        print("\n📊 Generating DataCard...")
        try:
            from generate_datacard import DataCardGenerator

            datacard_gen = DataCardGenerator()
            datacard_path = datacard_gen.save_datacard()
            artifacts["datacard"] = {
                "path": datacard_path,
                "status": "generated",
                "description": "Dataset documentation following DataCards standard",
            }
            print(f"✅ DataCard generated: {datacard_path}")
        except Exception as e:
            print(f"❌ DataCard generation failed: {e}")
            artifacts["datacard"] = {"status": "failed", "error": str(e)}

        # Generate ModelCard
        print("\n🤖 Generating ModelCard...")
        try:
            from generate_modelcard import ModelCardGenerator

            modelcard_gen = ModelCardGenerator()
            modelcard_path = modelcard_gen.save_modelcard()
            artifacts["modelcard"] = {
                "path": modelcard_path,
                "status": "generated",
                "description": "Model documentation following Google's Model Card standard",
            }
            print(f"✅ ModelCard generated: {modelcard_path}")
        except Exception as e:
            print(f"❌ ModelCard generation failed: {e}")
            artifacts["modelcard"] = {"status": "failed", "error": str(e)}

        # Generate SBOM
        print("\n📦 Generating Software Bill of Materials...")
        try:
            from generate_sbom import SBOMGenerator

            sbom_gen = SBOMGenerator()
            sbom_path = sbom_gen.save_sbom()
            artifacts["sbom"] = {
                "path": sbom_path,
                "status": "generated",
                "description": "Software Bill of Materials in CycloneDX format",
            }
            print(f"✅ SBOM generated: {sbom_path}")
        except Exception as e:
            print(f"❌ SBOM generation failed: {e}")
            artifacts["sbom"] = {"status": "failed", "error": str(e)}

        # Generate governance report
        print("\n📋 Generating Governance Report...")
        report_path = self.generate_governance_report(artifacts)
        artifacts["governance_report"] = {
            "path": report_path,
            "status": "generated",
            "description": "Comprehensive governance and compliance report",
        }
        print(f"✅ Governance report generated: {report_path}")

        return artifacts

    def generate_governance_report(self, artifacts: Dict[str, Any]) -> str:
        """Generate a comprehensive governance report."""
        report = {
            "title": "Trusted News Service - Governance Report",
            "generated_at": datetime.now().isoformat(),
            "version": "1.0.0",
            "artifacts": artifacts,
            "compliance_status": self.assess_compliance(artifacts),
            "recommendations": self.generate_recommendations(artifacts),
        }

        report_path = self.docs_dir / "governance_report.json"
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        # Also generate a human-readable markdown version
        self.generate_markdown_report(report)

        return str(report_path)

    def assess_compliance(self, artifacts: Dict[str, Any]) -> Dict[str, Any]:
        """Assess overall compliance status."""
        compliance = {
            "overall_status": "compliant",
            "requirements_met": [],
            "requirements_missing": [],
            "risk_assessment": "low",
        }

        required_artifacts = ["datacard", "modelcard", "sbom"]
        generated_count = sum(
            1
            for artifact in required_artifacts
            if artifacts.get(artifact, {}).get("status") == "generated"
        )

        compliance["requirements_met"] = [
            artifact
            for artifact in required_artifacts
            if artifacts.get(artifact, {}).get("status") == "generated"
        ]

        compliance["requirements_missing"] = [
            artifact
            for artifact in required_artifacts
            if artifacts.get(artifact, {}).get("status") != "generated"
        ]

        if generated_count < len(required_artifacts):
            compliance["overall_status"] = "partial"
            compliance["risk_assessment"] = "medium"
        else:
            compliance["overall_status"] = "compliant"
            compliance["risk_assessment"] = "low"

        return compliance

    def generate_recommendations(self, artifacts: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on generated artifacts."""
        recommendations = []

        if artifacts.get("datacard", {}).get("status") != "generated":
            recommendations.append(
                "Generate DataCard for dataset documentation and bias analysis"
            )

        if artifacts.get("modelcard", {}).get("status") != "generated":
            recommendations.append(
                "Generate ModelCard for model performance and limitations documentation"
            )

        if artifacts.get("sbom", {}).get("status") != "generated":
            recommendations.append(
                "Generate SBOM for dependency tracking and security analysis"
            )

        # Always include these recommendations
        recommendations.extend(
            [
                "Regular security audits and dependency updates",
                "Monitor model performance degradation in production",
                "Implement automated fairness and bias checks",
                "Establish incident response procedures for model failures",
                "Document data collection and labeling processes",
                "Create model retraining and update procedures",
            ]
        )

        return recommendations

    def generate_markdown_report(self, report: Dict[str, Any]) -> str:
        """Generate a human-readable markdown version of the governance report."""
        md_content = f"""# Trusted News Service - Governance Report

**Generated:** {report['generated_at']}
**Version:** {report['version']}

## Compliance Status

**Overall Status:** {report['compliance_status']['overall_status'].upper()}
**Risk Assessment:** {report['compliance_status']['risk_assessment'].upper()}

### Requirements Met
{chr(10).join(f"- ✅ {req}" for req in report['compliance_status']['requirements_met'])}

### Requirements Missing
{chr(10).join(f"- ❌ {req}" for req in report['compliance_status']['requirements_missing'])}

## Generated Artifacts

"""

        for artifact_name, artifact_info in report["artifacts"].items():
            status = "✅" if artifact_info.get("status") == "generated" else "❌"
            md_content += f"### {artifact_name.upper()} {status}\n\n"
            if "path" in artifact_info:
                md_content += f"**Path:** `{artifact_info['path']}`\n\n"
            if "description" in artifact_info:
                md_content += f"**Description:** {artifact_info['description']}\n\n"
            if "error" in artifact_info:
                md_content += f"**Error:** {artifact_info['error']}\n\n"

        md_content += "## Recommendations\n\n"
        for rec in report["recommendations"]:
            md_content += f"- {rec}\n"

        md_content += "\n## Next Steps\n\n"
        md_content += """1. Review all generated artifacts for accuracy
2. Address any missing requirements
3. Implement recommended security measures
4. Schedule regular governance reviews
5. Update documentation as system evolves

---
*This report was automatically generated by the Governance Artifacts Generator.*
"""

        markdown_path = self.docs_dir / "governance_report.md"
        with open(markdown_path, "w", encoding="utf-8") as f:
            f.write(md_content)

        return str(markdown_path)


def main():
    """Main entry point for governance artifact generation."""
    generator = GovernanceGenerator()

    try:
        artifacts = generator.generate_all_artifacts()

        print("\n" + "=" * 60)
        print("🎉 Governance artifact generation completed!")
        print("=" * 60)

        # Print summary
        generated = sum(1 for a in artifacts.values() if a.get("status") == "generated")
        total = len(artifacts)

        print(f"\n📊 Summary: {generated}/{total} artifacts generated successfully")

        for name, info in artifacts.items():
            status = "✅" if info.get("status") == "generated" else "❌"
            print(f"  {status} {name}: {info.get('path', info.get('error', 'N/A'))}")

        print("\n📁 All artifacts saved to docs/ directory")
        print("📋 Check governance_report.md for detailed compliance information")

    except Exception as e:
        print(f"❌ Governance artifact generation failed: {e}")
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
