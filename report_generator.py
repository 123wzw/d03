import json
import os
from datetime import datetime
from typing import List, Dict, Any
from pathlib import Path
from config import Config


class ReportGenerator:
    def __init__(self, output_dir: str = None):
        self.output_dir = Path(output_dir or Config.REPORT_DIR)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate(self, scan_results: List[Dict[str, Any]], 
                 analysis_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        timestamp = datetime.now().isoformat()
        
        total_files = len(scan_results)
        total_elements = sum(len(f["elements"]) for f in scan_results)
        total_analyzed = len(analysis_results)
        
        all_scores = [r["analysis"]["overall_score"] for r in analysis_results if r.get("analysis")]
        avg_score = sum(all_scores) / len(all_scores) if all_scores else 0
        
        total_bugs = sum(len(r["analysis"].get("potential_bugs", [])) for r in analysis_results if r.get("analysis"))
        total_perf_issues = sum(len(r["analysis"].get("performance_issues", [])) for r in analysis_results if r.get("analysis"))
        
        high_severity_bugs = sum(
            1 for r in analysis_results 
            if r.get("analysis")
            for bug in r["analysis"].get("potential_bugs", [])
            if bug.get("severity") == "high"
        )
        
        report = {
            "metadata": {
                "generated_at": timestamp,
                "total_files": total_files,
                "total_elements": total_elements,
                "total_analyzed": total_analyzed,
                "average_score": round(avg_score, 2)
            },
            "summary": {
                "total_potential_bugs": total_bugs,
                "high_severity_bugs": high_severity_bugs,
                "total_performance_issues": total_perf_issues
            },
            "files": self._group_by_file(scan_results, analysis_results),
            "all_issues": self._collect_all_issues(analysis_results)
        }
        
        return report
    
    def _group_by_file(self, scan_results: List[Dict[str, Any]], 
                       analysis_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        file_map = {f["file_path"]: f for f in scan_results}
        
        grouped = []
        for file_path, file_info in file_map.items():
            file_analyses = [
                a for a in analysis_results 
                if a["file_path"] == file_path
            ]
            
            element_scores = [
                a["analysis"]["overall_score"] 
                for a in file_analyses 
                if a.get("analysis")
            ]
            
            grouped.append({
                "file_path": file_info["file_path"],
                "relative_path": file_info["relative_path"],
                "file_type": file_info["file_type"],
                "total_lines": file_info["total_lines"],
                "total_elements": len(file_info["elements"]),
                "analyzed_elements": len(file_analyses),
                "average_score": round(sum(element_scores) / len(element_scores), 2) if element_scores else 0,
                "elements": self._merge_element_analysis(file_info["elements"], file_analyses)
            })
        
        return grouped
    
    def _merge_element_analysis(self, elements: List[Dict[str, Any]], 
                                analyses: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        analysis_map = {
            (a["element_name"], a["element_type"]): a["analysis"]
            for a in analyses
            if a.get("analysis")
        }
        
        merged = []
        for elem in elements:
            key = (elem["name"], elem["type"])
            analysis = analysis_map.get(key)
            
            merged_elem = {
                "name": elem["name"],
                "type": elem["type"],
                "start_line": elem["start_line"],
                "end_line": elem["end_line"],
                "analysis": analysis
            }
            merged.append(merged_elem)
        
        return merged
    
    def _collect_all_issues(self, analysis_results: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        all_bugs = []
        all_perf_issues = []
        all_best_practices = []
        
        for result in analysis_results:
            if not result.get("analysis"):
                continue
            
            analysis = result["analysis"]
            
            for bug in analysis.get("potential_bugs", []):
                bug["source_file"] = result["relative_path"]
                bug["element_name"] = result["element_name"]
                all_bugs.append(bug)
            
            for perf in analysis.get("performance_issues", []):
                perf["source_file"] = result["relative_path"]
                perf["element_name"] = result["element_name"]
                all_perf_issues.append(perf)
            
            for bp in analysis.get("best_practices", []):
                bp["source_file"] = result["relative_path"]
                bp["element_name"] = result["element_name"]
                all_best_practices.append(bp)
        
        all_bugs.sort(key=lambda x: {"high": 0, "medium": 1, "low": 2}.get(x.get("severity", "low"), 2))
        all_perf_issues.sort(key=lambda x: {"high": 0, "medium": 1, "low": 2}.get(x.get("severity", "low"), 2))
        
        return {
            "potential_bugs": all_bugs,
            "performance_issues": all_perf_issues,
            "best_practices": all_best_practices
        }
    
    def save_report(self, report: Dict[str, Any], filename: str = None) -> str:
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"code_quality_report_{timestamp}.json"
        
        file_path = self.output_dir / filename
        
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        return str(file_path)
    
    def print_summary(self, report: Dict[str, Any]):
        metadata = report["metadata"]
        summary = report["summary"]
        
        print("\n" + "="*60)
        print("代码质量审查报告摘要")
        print("="*60)
        print(f"生成时间: {metadata['generated_at']}")
        print(f"扫描文件数: {metadata['total_files']}")
        print(f"代码元素总数: {metadata['total_elements']}")
        print(f"已分析元素: {metadata['total_analyzed']}")
        print(f"平均质量评分: {metadata['average_score']}/100")
        print("-"*60)
        print(f"潜在Bug总数: {summary['total_potential_bugs']}")
        print(f"  - 高严重度Bug: {summary['high_severity_bugs']}")
        print(f"性能问题总数: {summary['total_performance_issues']}")
        print("="*60)
        
        if summary["high_severity_bugs"] > 0:
            print("\n⚠️  发现高严重度Bug，建议优先处理!")
        
        print("\n按文件统计:")
        for file_info in report["files"]:
            print(f"  {file_info['relative_path']}: {file_info['average_score']}/100")
        
        print("\n" + "="*60)
