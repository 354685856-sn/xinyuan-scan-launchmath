import XCTest
@testable import LaunchMath

final class LaunchMathTests: XCTestCase {
    func testBreakEvenForNinetyNineDollarAccountAtNineNinetyNine() {
        let plan = LaunchPlan(
            price: 9.99,
            appleCommission: 0.30,
            refundRate: 0,
            fixedCost: 99,
            targetProfit: 198,
            expectedDownloads: 30
        )

        XCTAssertEqual(plan.breakEvenDownloads, 15)
        XCTAssertEqual(plan.targetDownloads, 43)
    }

    func testRefundsIncreaseRequiredDownloads() {
        let clean = LaunchPlan(price: 4.99, appleCommission: 0.30, refundRate: 0, fixedCost: 99, targetProfit: 0, expectedDownloads: 0)
        let withRefunds = LaunchPlan(price: 4.99, appleCommission: 0.30, refundRate: 0.10, fixedCost: 99, targetProfit: 0, expectedDownloads: 0)

        XCTAssertGreaterThan(withRefunds.breakEvenDownloads, clean.breakEvenDownloads)
    }

    func testScenariosUseCurrentAssumptions() {
        let plan = LaunchPlan(price: 9.99, appleCommission: 0.15, refundRate: 0.05, fixedCost: 99, targetProfit: 198, expectedDownloads: 0)
        let scenarios = LaunchMath.scenarios(from: plan)

        XCTAssertEqual(scenarios.count, LaunchMath.pricePoints.count)
        XCTAssertEqual(scenarios.first?.price, 0.99)
        XCTAssertEqual(scenarios.last?.price, 99.99)
        XCTAssertTrue(scenarios.allSatisfy { $0.netPerDownload > 0 })
    }

    func testRecommendationTracksExpectedDownloads() {
        let underpriced = LaunchPlan(price: 4.99, appleCommission: 0.30, refundRate: 0, fixedCost: 99, targetProfit: 198, expectedDownloads: 10)
        let viable = LaunchPlan(price: 9.99, appleCommission: 0.30, refundRate: 0, fixedCost: 99, targetProfit: 198, expectedDownloads: 20)
        let strong = LaunchPlan(price: 9.99, appleCommission: 0.30, refundRate: 0, fixedCost: 99, targetProfit: 198, expectedDownloads: 50)

        XCTAssertEqual(underpriced.recommendation, .underpriced)
        XCTAssertEqual(viable.recommendation, .viable)
        XCTAssertEqual(strong.recommendation, .strong)
    }

    func testAccountLoopMilestonesUseFixedCostMultiples() {
        let plan = LaunchPlan(price: 4.99, appleCommission: 0.30, refundRate: 0.03, fixedCost: 99, targetProfit: 198, expectedDownloads: 30)
        let milestones = plan.accountLoopMilestones

        XCTAssertEqual(milestones.map(\.multiple), [1, 2, 3])
        XCTAssertEqual(milestones.map(\.downloads), [30, 59, 88])
        XCTAssertEqual(milestones.last?.revenueGoal, 297)
    }
}
