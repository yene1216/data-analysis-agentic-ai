"""Register all tools in the global tool registry at startup."""
from app.agent.tool_registry import tool_registry

# Analysis / inspection tools
from app.tools.analysis.inspect_tools import (
    InspectDatasetTool,
    ProfileDatasetTool,
    GetSchemaTool,
    GetColumnStatsTool,
    CountRowsTool,
)
from app.tools.analysis.stats_tools import (
    AggregateDataTool,
    CorrelationAnalysisTool,
    FilterRowsTool,
    SortDataTool,
    DescriptiveStatsTool,
    DetectOutliersTool,
    CalculateGrowthTool,
)

# Cleaning tools
from app.tools.cleaning.cleaning_tools import (
    DetectMissingValuesTool,
    DetectDuplicatesTool,
    FillMissingValuesTool,
    RemoveDuplicatesTool,
    ConvertDataTypeTool,
    NormalizeTextTool,
    DropColumnsTool,
)

# Visualization tools
from app.tools.visualization.viz_tools import (
    CreateBarChartTool,
    CreateLineChartTool,
    CreateScatterPlotTool,
    CreateHistogramTool,
    CreateHeatmapTool,
    CreateBoxPlotTool,
)

# SQL tools
from app.tools.sql.sql_tools import (
    GenerateSQLTool,
    ValidateSQLTool,
    ExecuteDuckDBQueryTool,
)

# Export tools
from app.tools.export.export_tools import (
    ExportCSVTool,
    ExportExcelTool,
    ExportParquetTool,
)


def register_all_tools() -> None:
    """Call once at application startup."""
    tools = [
        # Inspection
        InspectDatasetTool(),
        ProfileDatasetTool(),
        GetSchemaTool(),
        GetColumnStatsTool(),
        CountRowsTool(),
        # Stats & Analysis
        AggregateDataTool(),
        CorrelationAnalysisTool(),
        FilterRowsTool(),
        SortDataTool(),
        DescriptiveStatsTool(),
        DetectOutliersTool(),
        CalculateGrowthTool(),
        # Cleaning
        DetectMissingValuesTool(),
        DetectDuplicatesTool(),
        FillMissingValuesTool(),
        RemoveDuplicatesTool(),
        ConvertDataTypeTool(),
        NormalizeTextTool(),
        DropColumnsTool(),
        # Visualization
        CreateBarChartTool(),
        CreateLineChartTool(),
        CreateScatterPlotTool(),
        CreateHistogramTool(),
        CreateHeatmapTool(),
        CreateBoxPlotTool(),
        # SQL
        GenerateSQLTool(),
        ValidateSQLTool(),
        ExecuteDuckDBQueryTool(),
        # Export
        ExportCSVTool(),
        ExportExcelTool(),
        ExportParquetTool(),
    ]
    for tool in tools:
        tool_registry.register(tool)
