"""Tests for the CLI module."""

import pytest
import sys
from pathlib import Path
from unittest.mock import patch

from morseth.cli import create_parser, main, COMMAND_MAP


FIXTURES_DIR = Path(__file__).parent / "fixtures"
SAMPLE_PROJECT = FIXTURES_DIR / "sample_project"


class TestCreateParser:
    """Tests for create_parser."""

    def test_parser_creation(self):
        parser = create_parser()
        assert parser is not None

    def test_version_flag(self):
        parser = create_parser()
        with pytest.raises(SystemExit) as exc_info:
            parser.parse_args(["--version"])
        assert exc_info.value.code == 0

    def test_analyze_command(self):
        parser = create_parser()
        args = parser.parse_args(["analyze", "./src"])
        assert args.command == "analyze"
        assert args.source == "./src"

    def test_analyze_with_options(self):
        parser = create_parser()
        args = parser.parse_args(["analyze", "./src", "--lang", "python", "--filtration-steps", "30"])
        assert args.lang == "python"
        assert args.filtration_steps == 30

    def test_diff_command(self):
        parser = create_parser()
        args = parser.parse_args(["diff", "./before", "./after"])
        assert args.command == "diff"
        assert args.source1 == "./before"
        assert args.source2 == "./after"

    def test_drift_command(self):
        parser = create_parser()
        args = parser.parse_args(["drift", "./src", "--since", "3m"])
        assert args.command == "drift"
        assert args.since == "3m"

    def test_diagram_command(self):
        parser = create_parser()
        args = parser.parse_args(["diagram", "./src", "--output", "out.svg"])
        assert args.command == "diagram"
        assert args.output == "out.svg"

    def test_critical_command(self):
        parser = create_parser()
        args = parser.parse_args(["critical", "./src"])
        assert args.command == "critical"


class TestMainFunction:
    """Tests for the main CLI entry point."""

    def test_no_command_shows_help(self):
        # No command should print help and return 0
        result = main([])
        assert result == 0

    def test_analyze_nonexistent_path(self):
        result = main(["analyze", "/nonexistent/path"])
        assert result == 1

    def test_analyze_sample_project(self):
        result = main(["analyze", str(SAMPLE_PROJECT)])
        assert result == 0

    def test_diff_same_directory(self):
        result = main(["diff", str(SAMPLE_PROJECT), str(SAMPLE_PROJECT)])
        assert result == 0

    def test_diff_nonexistent_path(self):
        result = main(["diff", "/nonexistent", str(SAMPLE_PROJECT)])
        assert result == 1

    def test_critical_sample_project(self):
        result = main(["critical", str(SAMPLE_PROJECT)])
        assert result == 0

    def test_diagram_sample_project(self, tmp_path):
        output_file = tmp_path / "test_diagram.svg"
        result = main(["diagram", str(SAMPLE_PROJECT), "--output", str(output_file)])
        assert result == 0
        assert output_file.exists()
        content = output_file.read_text()
        assert "<svg" in content

    def test_diagram_barcode_type(self, tmp_path):
        output_file = tmp_path / "test_barcode.svg"
        result = main(["diagram", str(SAMPLE_PROJECT), "--output", str(output_file), "--type", "barcode"])
        assert result == 0
        assert output_file.exists()


class TestCommandMap:
    """Tests for the COMMAND_MAP."""

    def test_all_commands_present(self):
        assert "analyze" in COMMAND_MAP
        assert "diff" in COMMAND_MAP
        assert "drift" in COMMAND_MAP
        assert "diagram" in COMMAND_MAP
        assert "critical" in COMMAND_MAP
