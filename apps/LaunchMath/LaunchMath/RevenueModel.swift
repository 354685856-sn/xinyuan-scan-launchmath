import Foundation

struct LaunchPlan: Equatable {
    var price: Double
    var appleCommission: Double
    var refundRate: Double
    var fixedCost: Double
    var targetProfit: Double
    var expectedDownloads: Int

    var netPerDownload: Double {
        max(price * (1 - appleCommission) * (1 - refundRate), 0)
    }

    var breakEvenDownloads: Int {
        downloadsNeeded(for: fixedCost)
    }

    var targetDownloads: Int {
        downloadsNeeded(for: fixedCost + targetProfit)
    }

    var accountLoopMilestones: [AccountLoopMilestone] {
        [1, 2, 3].map { multiple in
            AccountLoopMilestone(
                multiple: multiple,
                revenueGoal: fixedCost * Double(multiple),
                downloads: downloadsNeeded(for: fixedCost * Double(multiple))
            )
        }
    }

    var expectedNetRevenue: Double {
        Double(expectedDownloads) * netPerDownload
    }

    var expectedProfit: Double {
        expectedNetRevenue - fixedCost
    }

    var marginAfterApple: Double {
        price * (1 - appleCommission)
    }

    var recommendation: LaunchRecommendation {
        if expectedDownloads >= targetDownloads {
            return .strong
        }
        if expectedDownloads >= breakEvenDownloads {
            return .viable
        }
        if expectedDownloads > 0 {
            return .underpriced
        }
        return .unknown
    }

    func downloadsNeeded(for amount: Double) -> Int {
        guard netPerDownload > 0 else { return 0 }
        return Int(ceil(amount / netPerDownload))
    }
}

enum LaunchRecommendation: String, Equatable {
    case strong = "Strong"
    case viable = "Viable"
    case underpriced = "Needs work"
    case unknown = "Unknown"

    var summary: String {
        switch self {
        case .strong:
            "Expected downloads clear the profit target."
        case .viable:
            "Expected downloads recover fixed costs but miss the profit target."
        case .underpriced:
            "Expected downloads do not recover fixed costs at this price."
        case .unknown:
            "Add expected downloads to score this launch."
        }
    }
}

struct PriceScenario: Identifiable, Equatable {
    let id = UUID()
    let price: Double
    let breakEvenDownloads: Int
    let targetDownloads: Int
    let netPerDownload: Double
}

struct AccountLoopMilestone: Identifiable, Equatable {
    var id: Int { multiple }
    let multiple: Int
    let revenueGoal: Double
    let downloads: Int
}

enum LaunchMath {
    static let pricePoints: [Double] = [
        0.99, 1.99, 2.99, 3.99, 4.99, 5.99, 6.99, 7.99, 8.99, 9.99,
        12.99, 14.99, 19.99, 24.99, 29.99, 39.99, 49.99, 59.99, 79.99, 99.99
    ]

    static func scenarios(from plan: LaunchPlan) -> [PriceScenario] {
        pricePoints.map { price in
            let candidate = LaunchPlan(
                price: price,
                appleCommission: plan.appleCommission,
                refundRate: plan.refundRate,
                fixedCost: plan.fixedCost,
                targetProfit: plan.targetProfit,
                expectedDownloads: plan.expectedDownloads
            )
            return PriceScenario(
                price: price,
                breakEvenDownloads: candidate.breakEvenDownloads,
                targetDownloads: candidate.targetDownloads,
                netPerDownload: candidate.netPerDownload
            )
        }
    }

    static func formatCurrency(_ value: Double) -> String {
        value.formatted(.currency(code: "USD").precision(.fractionLength(2)))
    }

    static func formatPercent(_ value: Double) -> String {
        value.formatted(.percent.precision(.fractionLength(0)))
    }
}
