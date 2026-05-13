import Foundation

@Observable
final class ScenarioStore {
    var price: Double {
        didSet { save() }
    }
    var appleCommission: Double {
        didSet { save() }
    }
    var refundRate: Double {
        didSet { save() }
    }
    var fixedCost: Double {
        didSet { save() }
    }
    var targetProfit: Double {
        didSet { save() }
    }
    var expectedDownloads: Int {
        didSet { save() }
    }

    private let defaults: UserDefaults

    init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
        price = defaults.object(forKey: Keys.price) as? Double ?? 9.99
        appleCommission = defaults.object(forKey: Keys.appleCommission) as? Double ?? 0.30
        refundRate = defaults.object(forKey: Keys.refundRate) as? Double ?? 0.03
        fixedCost = defaults.object(forKey: Keys.fixedCost) as? Double ?? 99
        targetProfit = defaults.object(forKey: Keys.targetProfit) as? Double ?? 198
        expectedDownloads = defaults.object(forKey: Keys.expectedDownloads) as? Int ?? 30
    }

    var plan: LaunchPlan {
        LaunchPlan(
            price: price,
            appleCommission: appleCommission,
            refundRate: refundRate,
            fixedCost: fixedCost,
            targetProfit: targetProfit,
            expectedDownloads: expectedDownloads
        )
    }

    func reset() {
        price = 9.99
        appleCommission = 0.30
        refundRate = 0.03
        fixedCost = 99
        targetProfit = 198
        expectedDownloads = 30
    }

    private func save() {
        defaults.set(price, forKey: Keys.price)
        defaults.set(appleCommission, forKey: Keys.appleCommission)
        defaults.set(refundRate, forKey: Keys.refundRate)
        defaults.set(fixedCost, forKey: Keys.fixedCost)
        defaults.set(targetProfit, forKey: Keys.targetProfit)
        defaults.set(expectedDownloads, forKey: Keys.expectedDownloads)
    }

    private enum Keys {
        static let price = "price"
        static let appleCommission = "appleCommission"
        static let refundRate = "refundRate"
        static let fixedCost = "fixedCost"
        static let targetProfit = "targetProfit"
        static let expectedDownloads = "expectedDownloads"
    }
}
