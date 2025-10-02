"""
Test runner script for all Pomodoro timer tests.

Usage:
    python run_tests.py                    # Run all tests
    python run_tests.py --unit             # Run only unit tests
    python run_tests.py --integration      # Run only integration tests
    python run_tests.py --coverage         # Run with coverage report
    python run_tests.py --verbose          # Run with verbose output
"""

import unittest
import sys
import os
import argparse
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


class PomodoroTestSuite:
    """Test suite manager for Pomodoro timer tests."""
    
    def __init__(self):
        self.test_dir = Path(__file__).parent
        self.project_root = self.test_dir.parent
    
    def discover_tests(self, pattern: str = 'test_*.py') -> unittest.TestSuite:
        """Discover tests matching the given pattern."""
        loader = unittest.TestLoader()
        return loader.discover(str(self.test_dir), pattern=pattern)
    
    def run_unit_tests(self) -> unittest.TestResult:
        """Run unit tests only."""
        loader = unittest.TestLoader()
        suite = unittest.TestSuite()
        
        # Add specific unit test modules
        unit_test_modules = [
            'test_timer',
            'test_api',
            'test_advanced'
        ]
        
        for module_name in unit_test_modules:
            try:
                module = loader.loadTestsFromName(f'tests.{module_name}')
                suite.addTest(module)
            except Exception as e:
                print(f"Warning: Could not load {module_name}: {e}")
        
        runner = unittest.TextTestRunner(verbosity=2)
        return runner.run(suite)
    
    def run_integration_tests(self) -> unittest.TestResult:
        """Run integration tests only."""
        loader = unittest.TestLoader()
        suite = loader.loadTestsFromName('tests.test_integration')
        runner = unittest.TextTestRunner(verbosity=2)
        return runner.run(suite)
    
    def run_all_tests(self, verbosity: int = 1) -> unittest.TestResult:
        """Run all tests."""
        suite = self.discover_tests()
        runner = unittest.TextTestRunner(verbosity=verbosity)
        return runner.run(suite)
    
    def run_with_coverage(self, test_type: str = 'all') -> None:
        """Run tests with coverage analysis."""
        try:
            import coverage
        except ImportError:
            print("Coverage.py not installed. Install with: pip install coverage")
            return
        
        # Start coverage
        cov = coverage.Coverage()
        cov.start()
        
        try:
            # Run tests based on type
            if test_type == 'unit':
                result = self.run_unit_tests()
            elif test_type == 'integration':
                result = self.run_integration_tests()
            else:
                result = self.run_all_tests()
            
            # Stop coverage and generate report
            cov.stop()
            cov.save()
            
            print("\n" + "="*50)
            print("COVERAGE REPORT")
            print("="*50)
            cov.report(show_missing=True)
            
            # Generate HTML report
            html_dir = self.project_root / 'htmlcov'
            cov.html_report(directory=str(html_dir))
            print(f"\nHTML coverage report generated in: {html_dir}")
            
        except Exception as e:
            print(f"Error during coverage analysis: {e}")
    
    def check_test_environment(self) -> bool:
        """Check if test environment is properly set up."""
        required_modules = [
            'pomodoro_app',
            'testable_timer', 
            'config'
        ]
        
        missing_modules = []
        for module in required_modules:
            try:
                __import__(module)
            except ImportError as e:
                missing_modules.append(f"{module}: {e}")
        
        if missing_modules:
            print("❌ Test environment check failed!")
            print("Missing modules:")
            for module in missing_modules:
                print(f"  - {module}")
            return False
        
        print("✅ Test environment check passed!")
        return True


def main():
    """Main test runner function."""
    parser = argparse.ArgumentParser(description='Run Pomodoro timer tests')
    parser.add_argument('--unit', action='store_true', 
                       help='Run only unit tests')
    parser.add_argument('--integration', action='store_true', 
                       help='Run only integration tests')
    parser.add_argument('--coverage', action='store_true', 
                       help='Run with coverage analysis')
    parser.add_argument('--verbose', '-v', action='store_true', 
                       help='Verbose output')
    parser.add_argument('--check-env', action='store_true', 
                       help='Check test environment')
    
    args = parser.parse_args()
    
    # Initialize test suite
    test_suite = PomodoroTestSuite()
    
    # Check environment if requested
    if args.check_env:
        if not test_suite.check_test_environment():
            return 1
        return 0
    
    # Check environment before running tests
    if not test_suite.check_test_environment():
        print("Please fix environment issues before running tests.")
        return 1
    
    print("🍅 Running Pomodoro Timer Tests")
    print("="*50)
    
    try:
        # Determine test type and verbosity
        verbosity = 2 if args.verbose else 1
        
        if args.coverage:
            # Run with coverage
            test_type = 'unit' if args.unit else 'integration' if args.integration else 'all'
            test_suite.run_with_coverage(test_type)
            result = None  # Coverage handles its own result reporting
        elif args.unit:
            # Run unit tests only
            print("Running unit tests...")
            result = test_suite.run_unit_tests()
        elif args.integration:
            # Run integration tests only  
            print("Running integration tests...")
            result = test_suite.run_integration_tests()
        else:
            # Run all tests
            print("Running all tests...")
            result = test_suite.run_all_tests(verbosity=verbosity)
        
        # Print summary
        if result:
            print("\n" + "="*50)
            print("TEST SUMMARY")
            print("="*50)
            print(f"Tests run: {result.testsRun}")
            print(f"Failures: {len(result.failures)}")
            print(f"Errors: {len(result.errors)}")
            print(f"Skipped: {len(result.skipped)}")
            
            if result.failures:
                print("\nFAILURES:")
                for test, traceback in result.failures:
                    print(f"  - {test}")
            
            if result.errors:
                print("\nERRORS:")
                for test, traceback in result.errors:
                    print(f"  - {test}")
            
            # Return appropriate exit code
            if result.failures or result.errors:
                print("\n❌ Some tests failed!")
                return 1
            else:
                print("\n✅ All tests passed!")
                return 0
        
        return 0
        
    except Exception as e:
        print(f"❌ Error running tests: {e}")
        return 1


if __name__ == '__main__':
    sys.exit(main())