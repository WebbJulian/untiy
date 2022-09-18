"""
Test runner for L1 blockchain tests
"""

import unittest
import sys
import os
import time
from io import StringIO

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

def run_unit_tests():
    """Run unit tests"""
    print("Running unit tests...")
    print("=" * 50)
    
    # Discover and run unit tests
    loader = unittest.TestLoader()
    start_dir = os.path.join(os.path.dirname(__file__), 'unit')
    suite = loader.discover(start_dir, pattern='test_*.py')
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result

def run_integration_tests():
    """Run integration tests"""
    print("\nRunning integration tests...")
    print("=" * 50)
    
    # Discover and run integration tests
    loader = unittest.TestLoader()
    start_dir = os.path.join(os.path.dirname(__file__), 'integration')
    suite = loader.discover(start_dir, pattern='test_*.py')
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result

def run_all_tests():
    """Run all tests"""
    print("L1 Blockchain Test Suite")
    print("=" * 50)
    print(f"Test run started at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Run unit tests
    unit_result = run_unit_tests()
    
    # Run integration tests
    integration_result = run_integration_tests()
    
    # Summary
    print("\n" + "=" * 50)
    print("TEST SUMMARY")
    print("=" * 50)
    
    total_tests = unit_result.testsRun + integration_result.testsRun
    total_failures = len(unit_result.failures) + len(integration_result.failures)
    total_errors = len(unit_result.errors) + len(integration_result.errors)
    total_skipped = len(unit_result.skipped) + len(integration_result.skipped)
    
    print(f"Total tests run: {total_tests}")
    print(f"Failures: {total_failures}")
    print(f"Errors: {total_errors}")
    print(f"Skipped: {total_skipped}")
    print(f"Success rate: {((total_tests - total_failures - total_errors) / total_tests * 100):.1f}%")
    
    if total_failures > 0:
        print("\nFAILURES:")
        for test, traceback in unit_result.failures + integration_result.failures:
            print(f"- {test}: {traceback}")
    
    if total_errors > 0:
        print("\nERRORS:")
        for test, traceback in unit_result.errors + integration_result.errors:
            print(f"- {test}: {traceback}")
    
    print(f"\nTest run completed at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    return total_failures == 0 and total_errors == 0

def run_specific_test(test_module, test_class=None, test_method=None):
    """Run specific test"""
    print(f"Running specific test: {test_module}")
    if test_class:
        print(f"Class: {test_class}")
    if test_method:
        print(f"Method: {test_method}")
    print("=" * 50)
    
    # Import test module
    try:
        if '.' in test_module:
            module_parts = test_module.split('.')
            module = __import__(test_module)
            for part in module_parts[1:]:
                module = getattr(module, part)
        else:
            module = __import__(test_module)
        
        # Get test class
        if test_class:
            test_class_obj = getattr(module, test_class)
            suite = unittest.TestLoader().loadTestsFromTestCase(test_class_obj)
        else:
            suite = unittest.TestLoader().loadTestsFromModule(module)
        
        # Filter by method if specified
        if test_method:
            suite = unittest.TestSuite()
            for test in suite:
                if test_method in str(test):
                    suite.addTest(test)
        
        # Run tests
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        
        return len(result.failures) == 0 and len(result.errors) == 0
        
    except ImportError as e:
        print(f"Error importing test module: {e}")
        return False
    except AttributeError as e:
        print(f"Error finding test class or method: {e}")
        return False

def generate_test_report():
    """Generate detailed test report"""
    print("Generating test report...")
    
    # Capture test output
    old_stdout = sys.stdout
    sys.stdout = StringIO()
    
    try:
        # Run tests
        success = run_all_tests()
        output = sys.stdout.getvalue()
        
        # Write report to file
        report_file = os.path.join(os.path.dirname(__file__), 'test_report.txt')
        with open(report_file, 'w') as f:
            f.write("L1 Blockchain Test Report\n")
            f.write("=" * 50 + "\n")
            f.write(f"Generated at: {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write(output)
        
        print(f"Test report saved to: {report_file}")
        return success
        
    finally:
        sys.stdout = old_stdout

if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='L1 Blockchain Test Runner')
    parser.add_argument('--unit', action='store_true', help='Run only unit tests')
    parser.add_argument('--integration', action='store_true', help='Run only integration tests')
    parser.add_argument('--specific', type=str, help='Run specific test module')
    parser.add_argument('--class', type=str, dest='test_class', help='Run specific test class')
    parser.add_argument('--method', type=str, help='Run specific test method')
    parser.add_argument('--report', action='store_true', help='Generate test report')
    
    args = parser.parse_args()
    
    if args.unit:
        success = run_unit_tests()
    elif args.integration:
        success = run_integration_tests()
    elif args.specific:
        success = run_specific_test(args.specific, args.test_class, args.method)
    elif args.report:
        success = generate_test_report()
    else:
        success = run_all_tests()
    
    sys.exit(0 if success else 1)
